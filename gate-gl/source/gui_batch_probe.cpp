// SPDX-License-Identifier: GPL-2.0-or-later
#include "gui_batch_probe.hpp"
#include "guilib/GUITextureGL.h"
#include "texture_platform.hpp"
#include "real_shader_platform.hpp"
#include "rendering/MatrixGL.h"
#include "shader_platform.hpp"
#include <algorithm>
#include <cmath>
#include <memory>
#include <array>
#include <utility>

namespace kodi_gui_batch_probe {
namespace {
constexpr int W=32,H=32;
using Color=std::array<unsigned char,4>;
constexpr std::array<Color,4> mainPixels{{{{255,64,32,255}},{{64,255,32,255}},
                                          {{32,64,255,255}},{{64,255,32,255}}}};
constexpr std::array<Color,4> diffusePixels{{{{255,128,255,255}},{{128,255,255,255}},
                                             {{255,255,128,255}},{{128,255,255,255}}}};
constexpr std::array<float,4> background{{.1f,.2f,.3f,.4f}};
constexpr std::array<unsigned,4> tint{{192,128,64,128}};
constexpr std::array<GLushort,12> indices{{0,1,2,2,3,0,4,5,6,6,7,4}};
std::unique_ptr<CTexture> MakeTexture(const std::array<Color,4>& colors) {
  std::array<unsigned char,16> bgra{};
  for(unsigned i=0;i<4;i++) {
    bgra[i*4]=colors[i][2];bgra[i*4+1]=colors[i][1];bgra[i*4+2]=colors[i][0];bgra[i*4+3]=colors[i][3];
  }
  auto texture=CTexture::CreateTexture();
  texture->SetScalingMethod(TEXTURE_SCALING::NEAREST);
  if(!texture->LoadFromMemory(2,2,8,XB_FMT_A8R8G8B8,false,bgra.data())||!texture->GetPixels())return {};
  return texture;
}
GLuint TextureId(CTexture& texture,unsigned unit) {
  texture.BindToUnit(unit);GLint id=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&id);glActiveTexture(GL_TEXTURE0);
  return id>0?static_cast<GLuint>(id):0;
}
class BatchFixture final:public CGUITextureGL {
public:
  explicit BatchFixture(const CTextureInfo& info):CGUITextureGL(0,0,32,32,info){}
  bool InstallMain(const CTextureArray& source) {
    if(source.size()!=1)return false;
    m_texture=source; // copia originale, shared_ptr autentici
    m_frameWidth=m_texture.m_width;m_frameHeight=m_texture.m_height;
    m_isAllocated=NORMAL;return true;
  }
  bool InstallDiffuse(const CTextureArray& source) {
    if(source.size()!=1)return false;
    m_diffuse=source;return true;
  }
  long MainOwners() const{return m_texture.size()?m_texture.m_textures[0].use_count():0;}
  long DiffuseOwners() const{return m_diffuse.size()?m_diffuse.m_textures[0].use_count():0;}
  GLuint MainId(){return m_texture.size()?TextureId(*m_texture.m_textures[0],0):0;}
  GLuint DiffuseId(){return m_diffuse.size()?TextureId(*m_diffuse.m_textures[0],1):0;}
  void ClearArrays(){m_texture.Reset();m_diffuse.Reset();m_isAllocated=NO;}
  void TwoQuads(UTILS::COLOR::Color color,Phase& result) {
    Begin(color);
    const CRect uv(0,0,2.f/16.f,1.f);
    float x0[]={-.875f,-.125f,-.125f,-.875f};
    float x1[]={.125f,.875f,.875f,.125f};
    float y[]={-.75f,-.75f,.75f,.75f},z[]={0,0,0,0};
    Draw(x0,y,z,uv,uv,0);
    Draw(x1,y,z,uv,uv,4); // orientamento trasposto reale
    result.vertices=GateVertexCount();
    result.indices=GateIndices().size();
    result.exactIndices=result.indices==indices.size()
      &&std::equal(GateIndices().begin(),GateIndices().end(),indices.begin());
    End();
    result.mode=static_cast<unsigned>(kodi_texture_platform::LastShaderMode());
  }
};
bool near(const Color& actual,const Color& want) {
  for(unsigned i=0;i<4;i++)if(std::abs(int(actual[i])-int(want[i]))>3)return false;
  return true;
}
Color expected(unsigned phase,unsigned sample) {
  if(sample==8)return {26,51,77,102};
  const unsigned local=sample%4;
  const unsigned mainIndex=sample<4?local:(local%2)*2+(local/2);
  // m_info.orientation=4: diffuse ruotato secondo le sue coordinate,
  // indipendente dall'orientamento passato al Draw della texture principale.
  const unsigned diffuseIndex=(local%2)*2+(local/2);
  const bool useDiffuse=phase>=2,tinted=phase==1||phase==3;
  std::array<float,4> p{};
  for(unsigned c=0;c<4;c++){
    p[c]=mainPixels[mainIndex][c]/255.f;
    if(useDiffuse)p[c]*=diffusePixels[diffuseIndex][c]/255.f;
    if(tinted)p[c]*=tint[c]/255.f;
  }
  if(tinted){
    for(unsigned c=0;c<3;c++)p[c]=p[c]*p[3]+background[c]*(1.f-p[3]);
    p[3]=p[3]*(1.f-background[3])+background[3];
  }
  Color result{};for(unsigned c=0;c<4;c++)result[c]=static_cast<unsigned char>(std::lround(std::clamp(p[c],0.f,1.f)*255.f));
  return result;
}
}
Result Run(GLuint fbo) {
  Result result;
  CGraphicContext context;
  kodi_real_shader_platform::Inputs inputs(context,H);
  CGLShader solid("gl_shader_vert_default.glsl","gl_shader_frag_default.glsl","");
  CGLShader textured("gl_shader_frag_texture.glsl","");
  CGLShader noBlend("gl_shader_frag_texture_noblend.glsl","");
  CGLShader multi("gl_shader_frag_multi.glsl","");
  CGLShader multiColor("gl_shader_frag_multi_blendcolor.glsl","");
  kodi_texture_platform::Scope scope(context,solid,textured,&noBlend,&multi,&multiColor);
  const unsigned beforeErrors=kodi_shader_platform::ErrorCount();
  std::array<CGLShader*,5> shaders{{&solid,&textured,&noBlend,&multi,&multiColor}};
  bool ok=true;for(auto* s:shaders)ok=s->CompileAndLink()&&s->OK()&&ok;
  GLuint vao=0;glGenVertexArrays(1,&vao);glBindVertexArray(vao);ok=vao!=0&&ok;
  glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,W,H);
  glMatrixProject.Clear();glMatrixModview.Clear();
  glMatrixProject->LoadIdentity();glMatrixModview->LoadIdentity();
  glMatrixProject.Load();glMatrixModview.Load();

  CTextureInfo info;info.orientation=4;
  CGUITextureGL::Register();
  std::unique_ptr<CGUITexture> factory(CGUITexture::CreateTexture(1,2,30,31,info));
  result.factory=factory&&factory->GetXPosition()==1&&factory->GetYPosition()==2
    &&factory->GetWidth()==30&&factory->GetHeight()==31&&!factory->IsAllocated();
  factory.reset();
  CTextureMap mainMap("fixture-main",2,2,0),diffuseMap("fixture-diffuse",2,2,0);
  auto mainTex=MakeTexture(mainPixels),diffuseTex=MakeTexture(diffusePixels);
  ok=mainTex&&diffuseTex&&ok;
  mainMap.Add(std::move(mainTex),2);diffuseMap.Add(std::move(diffuseTex),2);
  BatchFixture fixture(info);
  CTextureArray retained;
  GLuint mainId=0,diffuseId=0;
  if(ok) {
    ok=fixture.InstallMain(mainMap.GetTexture())&&ok;
    retained=mainMap.GetTexture(); // secondo riferimento della vera CTextureMap
    result.mainRefs=ok&&fixture.MainOwners()==3&&retained.size()==1
      &&retained.m_textures[0].use_count()==3&&mainMap.GetMemoryUsage()>128;
    constexpr unsigned modes[]={2,1,3,4};
    for(unsigned phase=0;phase<4&&ok;phase++) {
      if(phase==2) {
        ok=fixture.InstallDiffuse(diffuseMap.GetTexture())&&ok;
        result.diffuseRefs=ok&&fixture.DiffuseOwners()==2;
      }
      glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);
      glClearColor(background[0],background[1],background[2],background[3]);glClear(GL_COLOR_BUFFER_BIT);
      auto& p=result.phases[phase];
      fixture.TwoQuads((phase&1)?0x80c08040:0xffffffff,p);
      glFinish();
      for(auto& sample:p.samples)glReadPixels(sample.x,sample.y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,sample.got.data());
      bool pixels=true;
      for(unsigned i=0;i<p.samples.size();i++)pixels=near(p.samples[i].got,expected(phase,i))&&pixels;
      ok=p.vertices==8&&p.indices==12&&p.exactIndices&&p.mode==modes[phase]&&pixels&&kodi_texture_platform::ShaderOK()&&ok;
      if(phase==0) {
        std::unique_ptr<CGUITexture> clone(fixture.Clone());
        result.clone=clone&&!clone->IsAllocated()&&clone->GetWidth()==32&&clone->GetHeight()==32;
      }
    }
    mainId=fixture.MainId();diffuseId=fixture.DiffuseId();
    const bool first=!mainMap.Release(),last=mainMap.Release(),lastDiffuse=diffuseMap.Release();
    mainMap.Flush();diffuseMap.Flush();
    result.mapReleased=first&&last&&lastDiffuse&&mainMap.IsEmpty()&&diffuseMap.IsEmpty();
    result.ownerRetained=fixture.MainOwners()==2&&fixture.DiffuseOwners()==1
      &&kodi_texture_platform::PendingReleases()==0&&mainId&&diffuseId
      &&glIsTexture(mainId)==GL_TRUE&&glIsTexture(diffuseId)==GL_TRUE;
  }
  fixture.ClearArrays();
  result.diffuseDeferred=retained.size()==1&&retained.m_textures[0].use_count()==1
      &&kodi_texture_platform::PendingReleases()==1&&diffuseId&&glIsTexture(diffuseId)==GL_TRUE;
  retained.Reset();
  result.bothDeferred=kodi_texture_platform::PendingReleases()==2&&mainId&&diffuseId
      &&glIsTexture(mainId)==GL_TRUE&&glIsTexture(diffuseId)==GL_TRUE;
  // Anche un errore del test non deve lasciare una coda pendente.
  mainMap.Flush();diffuseMap.Flush();
  kodi_texture_platform::FlushReleases();
  result.flushed=kodi_texture_platform::PendingReleases()==0&&mainId&&diffuseId
      &&glIsTexture(mainId)==GL_FALSE&&glIsTexture(diffuseId)==GL_FALSE;
  result.freed=true;
  for(auto* s:shaders){const GLuint p=s->ProgramHandle();s->Free();result.freed=p&&!s->OK()&&glIsProgram(p)==GL_FALSE&&result.freed;}
  glBindVertexArray(0);glDeleteVertexArrays(1,&vao);glDisable(GL_BLEND);
  kodi_shader_platform::VerifyGLState();
  result.pass=ok&&result.factory&&result.clone&&result.mainRefs&&result.diffuseRefs&&result.mapReleased
      &&result.ownerRetained&&result.diffuseDeferred&&result.bothDeferred&&result.flushed&&result.freed
      &&kodi_texture_platform::ShaderOK()&&kodi_shader_platform::ErrorCount()==beforeErrors;
  return result;
}
}
