// SPDX-License-Identifier: GPL-2.0-or-later
#include "gui_render_probe.hpp"
#include "guilib/GUITextureGL.h"
#include "texture_platform.hpp"
#include "real_shader_platform.hpp"
#include "rendering/MatrixGL.h"
#include "shader_platform.hpp"
#include <algorithm>
#include <cmath>
#include <memory>
#include <utility>
namespace kodi_gui_render_probe {
namespace {
constexpr int W=32,H=32;
using Color=std::array<unsigned char,4>;
constexpr std::array<Color,9> cells{{
 {{255,32,32,255}},{{64,255,32,255}},{{32,64,255,255}},
 {{255,255,64,255}},{{32,255,255,255}},{{255,64,255,255}},
 {{128,64,32,255}},{{64,128,255,255}},{{192,192,192,255}}
}};
constexpr Color background{{26,51,77,102}};
constexpr std::array<float,4> bg{{.1f,.2f,.3f,.4f}};
constexpr std::array<unsigned,8> quadCounts{{9,8,6,9,1,1,9,9}};
constexpr std::array<unsigned,8> modes{{2,2,2,2,2,2,1,2}};
std::unique_ptr<CTexture> MakeTexture() {
  std::array<unsigned char,6*6*4> pixels{};
  for(unsigned y=0;y<6;y++)for(unsigned x=0;x<6;x++){
    const auto& c=cells[(y/2)*3+x/2];const auto i=(y*6+x)*4;
    pixels[i]=c[2];pixels[i+1]=c[1];pixels[i+2]=c[0];pixels[i+3]=c[3];
  }
  auto t=CTexture::CreateTexture();t->SetScalingMethod(TEXTURE_SCALING::NEAREST);
  if(!t->LoadFromMemory(6,6,24,XB_FMT_A8R8G8B8,false,pixels.data())||!t->GetPixels())return {};
  return t;
}
class Fixture:public CGUITextureGL {
public:
  Fixture(float x,float y,float w,float h,const CTextureInfo& info):CGUITextureGL(x,y,w,h,info){}
  bool Install(const CTextureArray& a) {
    if(a.size()!=1)return false;
    m_texture=a;m_frameWidth=m_texture.m_width;m_frameHeight=m_texture.m_height;
    m_isAllocated=NORMAL;return CalculateSize();
  }
  bool Resize(){return CalculateSize();}
  void Clear(){m_texture.Reset();m_isAllocated=NO;}
  GLuint Id(){m_texture.m_textures[0]->BindToUnit(0);GLint id=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&id);return id;}
  long Owners()const{return m_texture.m_textures[0].use_count();}
};
// Solo osservazione: ogni eventuale chiamata inoltrata al vero CGUITextureGL.
class HiddenFixture final:public Fixture {
public:
  using Fixture::Fixture;
  unsigned begins=0,draws=0,ends=0;
  bool Visible() const{return m_visible;}
protected:
  void Begin(UTILS::COLOR::Color color) override {++begins;CGUITextureGL::Begin(color);}
  void Draw(float* x,float* y,float* z,const CRect& t,const CRect& d,int orientation) override {
    ++draws;CGUITextureGL::Draw(x,y,z,t,d,orientation);
  }
  void End() override {++ends;CGUITextureGL::End();}
};
bool near(const Color& actual,const Color& want) {
  for(unsigned i=0;i<4;i++)if(std::abs(int(actual[i])-int(want[i]))>3)return false;
  return true;
}
bool equalRect(const CRect& a,const CRect& b) {
  return std::abs(a.x1-b.x1)<.01f&&std::abs(a.y1-b.y1)<.01f
      &&std::abs(a.x2-b.x2)<.01f&&std::abs(a.y2-b.y2)<.01f;
}
Color expected(unsigned phase,unsigned sample) {
  if(sample==9||(phase==1&&sample==4)||(phase==2&&sample%3==0))return background;
  const auto i=phase==3?(sample%3)*3+sample/3:sample;
  Color c=cells[i];
  if(phase==6) {
    // Colore costante CTextureInfo e SetAlpha, fusione separata originale.
    constexpr float alpha=128.f/255.f;
    constexpr float tint[]={192.f/255.f,128.f/255.f,64.f/255.f};
    for(unsigned k=0;k<3;k++)c[k]=static_cast<unsigned char>(std::lround((c[k]/255.f*tint[k]*alpha+bg[k]*(1-alpha))*255.f));
    c[3]=static_cast<unsigned char>(std::lround((alpha*(1-bg[3])+bg[3])*255.f));
  }
  return c;
}
void clear() {
  glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);
  glClearColor(bg[0],bg[1],bg[2],bg[3]);glClear(GL_COLOR_BUFFER_BIT);
}
bool indexPattern(const std::vector<GLushort>& v,unsigned quads) {
  if(v.size()!=quads*6)return false;
  constexpr unsigned local[]={0,1,2,2,3,0};
  for(unsigned q=0;q<quads;q++)for(unsigned i=0;i<6;i++)if(v[q*6+i]!=q*4+local[i])return false;
  return true;
}
}
Result Run(GLuint fbo) {
  Result result;
  CGraphicContext context;
  kodi_real_shader_platform::Inputs inputs(context,H);
  CGLShader solid("gl_shader_vert_default.glsl","gl_shader_frag_default.glsl","");
  CGLShader textured("gl_shader_frag_texture.glsl","");
  CGLShader noBlend("gl_shader_frag_texture_noblend.glsl","");
  kodi_texture_platform::Scope scope(context,solid,textured,&noBlend);
  RESOLUTION_INFO resolution(W,H,1.f,"FBO 32x32");
  kodi_texture_platform::ResolutionScope resolutionScope(resolution);
  const unsigned beforeErrors=kodi_shader_platform::ErrorCount();
  std::array<CGLShader*,3> shaders{{&solid,&textured,&noBlend}};
  bool ok=true;for(auto* s:shaders)ok=s->CompileAndLink()&&s->OK()&&ok;
  GLuint vao=0;glGenVertexArrays(1,&vao);glBindVertexArray(vao);ok=vao!=0&&ok;
  glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,W,H);
  glMatrixProject.Clear();glMatrixModview.Clear();
  glMatrixProject->LoadIdentity();glMatrixProject->Ortho2D(0,W,0,H);
  glMatrixModview->LoadIdentity();
  glMatrixProject.Load();glMatrixModview.Load();

  context.SetTransform(TransformMatrix(),2.f,1.f);
  result.aspectPixels=std::abs(context.GetScalingPixelRatio()-.5f)<.001f;
  context.RemoveTransform();
  result.aspectPixels=result.aspectPixels&&std::abs(context.GetScalingPixelRatio()-1.f)<.001f;
  CTextureMap map("fixture-nine-slice",6,6,0);
  auto texture=MakeTexture();ok=texture&&ok;
  if(texture)map.Add(std::move(texture),0);
  CTextureArray source=map.GetTexture();
  GLuint id=0;
  for(unsigned phase=0;phase<8&&ok;phase++) {
    CTextureInfo info;info.border=CRect(2,2,2,2);
    if(phase==1)info.m_infill=false;
    if(phase==3)info.orientation=4;
    if(phase==4||phase==5)info.border=CRect(0,0,0,0);
    if(phase==6)info.diffuseColor=0xffc08040;
    const bool aspect=phase==4||phase==5;
    Fixture fixture(4,aspect?10:4,24,aspect?12:24,info);
    if(aspect)fixture.SetAspectRatio(CAspectRatio(phase==4?CAspectRatio::AR_KEEP:CAspectRatio::AR_SCALE));
    if(phase==6)fixture.SetAlpha(128);
    if(!fixture.Install(source)){ok=false;fixture.Clear();break;}
    if(phase==7) {
      // Pixel non interi, traslazione originale e arrotondamento MathUtils.
      fixture.SetPosition(3.6f,3.6f);ok=fixture.Resize()&&ok;
      context.SetTransform(TransformMatrix::CreateTranslation(1.f,1.f));
    }
    const CRect wanted=phase==4?CRect(10,10,22,22):phase==5?CRect(4,4,28,28):
      phase==7?CRect(3.6f,3.6f,27.6f,27.6f):CRect(4,4,28,28);
    auto& p=result.phases[phase];
    p.rect=equalRect(fixture.GetRenderRect(),wanted);
    clear();
    const bool outer=phase==2;
    if(outer)ok=context.SetClipRegion(16,0,16,32)&&ok;
    fixture.Render();glFinish();
    p.mode=static_cast<unsigned>(kodi_texture_platform::LastShaderMode());
    p.vertices=fixture.GateVertexCount();p.indices=fixture.GateIndices().size();
    p.exactIndices=indexPattern(fixture.GateIndices(),quadCounts[phase]);
    if(outer) {
      CRect v(0,0,32,32),uv(0,0,1,1);context.ClipRect(v,uv);
      p.clipRestored=equalRect(v,CRect(16,0,32,32))&&equalRect(uv,CRect(.5f,0,1,1));
      context.RestoreClipRegion();
    } else p.clipRestored=true;
    if(phase==7)context.RemoveTransform();
    CRect v(0,0,32,32),uv(0,0,1,1);context.ClipRect(v,uv);
    p.clipRestored=p.clipRestored&&equalRect(v,CRect(0,0,32,32))&&equalRect(uv,CRect(0,0,1,1));
    for(unsigned i=0;i<10;i++) {
      auto& s=p.samples[i];
      if(i==9){s.x=phase==4?5:phase==5?16:phase==7?4:1;s.y=phase==4?16:phase==5?5:phase==7?4:1;}
      else if(phase==4){constexpr int a[]={11,16,20};s.x=a[i%3];s.y=a[i/3];}
      else if(phase==5){constexpr int x[]={5,16,26},y[]={10,16,21};s.x=x[i%3];s.y=y[i/3];}
      else if(phase==7){constexpr int a[]={5,16,27};s.x=a[i%3];s.y=a[i/3];}
      else {constexpr int a[]={4,16,27};s.x=a[i%3];s.y=a[i/3];}
      glReadPixels(s.x,s.y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,s.got.data());
      ok=near(s.got,expected(phase,i))&&ok;
    }
    ok=p.rect&&p.clipRestored&&p.exactIndices&&p.vertices==quadCounts[phase]*4&&p.indices==quadCounts[phase]*6
      &&p.mode==modes[phase]&&kodi_texture_platform::ShaderOK()&&ok;
    id=fixture.Id();ok=id&&fixture.Owners()==3&&ok;fixture.Clear();
  }
  if(source.size()==1) {
    // Nessun batch quando nascosto, clamp delle dimensioni dall'implementazione originale.
    CTextureInfo info;info.border=CRect(2,2,2,2);
    HiddenFixture hidden(4,4,24,24,info);
    result.hiddenInstalled=hidden.Install(source);
    if(result.hiddenInstalled){
      // Mantiene esattamente il controllo originale (nessuna lettura
      // intermedia che potrebbe alterare il comportamento del provider).
      clear();result.hiddenChanged=hidden.SetVisible(false);
      result.hiddenInvisible=!hidden.Visible();
      hidden.Render();glFinish();
      glReadPixels(16,16,1,1,GL_RGBA,GL_UNSIGNED_BYTE,result.hiddenGot.data());
      // Controllo indipendente della sola cancellazione, colore diverso
      // da sfondo e texture; nessun Draw/Begin/End tra clear e lettura.
      constexpr Color control{{51,102,153,204}};
      glClearColor(.2f,.4f,.6f,.8f);glClear(GL_COLOR_BUFFER_BIT);glFinish();
      glReadPixels(16,16,1,1,GL_RGBA,GL_UNSIGNED_BYTE,result.clearControlBefore.data());
      hidden.Render();glFinish();
      glReadPixels(16,16,1,1,GL_RGBA,GL_UNSIGNED_BYTE,result.clearControlAfter.data());
      result.hiddenBegin=hidden.begins;result.hiddenDraw=hidden.draws;result.hiddenEnd=hidden.ends;
      result.hiddenVertices=hidden.GateVertexCount();result.hiddenIndices=hidden.GateIndices().size();
      result.hidden=result.hiddenChanged&&result.hiddenInvisible&&!result.hiddenBegin&&!result.hiddenDraw
        &&!result.hiddenEnd&&!result.hiddenVertices&&!result.hiddenIndices
        &&near(result.hiddenGot,background)&&near(result.clearControlBefore,control)
        &&near(result.clearControlAfter,control)&&result.clearControlBefore==result.clearControlAfter;
      result.borderClamp=hidden.SetWidth(1)&&hidden.SetHeight(1)&&hidden.GetWidth()==4&&hidden.GetHeight()==4;
    }
    hidden.Clear();
  }
  result.mapReleased=map.Release();map.Flush();
  result.mapReleased=result.mapReleased&&map.IsEmpty()&&source.size()==1&&source.m_textures[0].use_count()==1
      &&kodi_texture_platform::PendingReleases()==0&&id&&glIsTexture(id)==GL_TRUE;
  source.Reset();result.deferred=kodi_texture_platform::PendingReleases()==1&&id&&glIsTexture(id)==GL_TRUE;
  map.Flush();kodi_texture_platform::FlushReleases();
  result.flushed=kodi_texture_platform::PendingReleases()==0&&id&&glIsTexture(id)==GL_FALSE;
  result.freed=true;
  for(auto* s:shaders){const GLuint p=s->ProgramHandle();s->Free();result.freed=p&&!s->OK()&&glIsProgram(p)==GL_FALSE&&result.freed;}
  glBindVertexArray(0);glDeleteVertexArrays(1,&vao);glDisable(GL_BLEND);
  kodi_shader_platform::VerifyGLState();
  result.pass=ok&&result.hidden&&result.borderClamp&&result.aspectPixels&&result.mapReleased&&result.deferred&&result.flushed&&result.freed
      &&kodi_texture_platform::ShaderOK()&&kodi_shader_platform::ErrorCount()==beforeErrors;
  return result;
}
}
