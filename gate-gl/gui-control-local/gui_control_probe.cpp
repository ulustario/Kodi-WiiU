// SPDX-License-Identifier: GPL-2.0-or-later
#include "gui_control_probe.hpp"
#include "screen.hpp"
#include "gui_local_control.hpp"
#include "guilib/GUITextureGL.h"
#include "texture_platform.hpp"
#include "real_shader_platform.hpp"
#include "rendering/MatrixGL.h"
#include "shader_platform.hpp"
#include "gui_manager_probe.hpp"
#include "ServiceBroker.h"
#include "kodi_clog_original.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
namespace kodi_gui_control_probe {
namespace {
using Color=std::array<unsigned char,4>;
constexpr std::array<Color,6> edge{{{{31,13,7,255}},{{96,160,224,255}},{{220,90,30,255}},{{200,20,90,255}},{{50,210,110,255}},{{30,180,210,255}}}};
constexpr std::array<Color,6> second{{{{12,34,56,255}},{{78,90,12,255}},{{90,12,78,255}},{{120,66,33,255}},{{60,110,220,255}},{{210,30,180,255}}}};
struct Test {kodi_xbt_probe::Output out;unsigned checks=0,fails=0;
 void check(const std::string& n,bool ok){++checks;fails+=!ok;out("KODI_GUI_CONTROL_CHECK "+n+(ok?" PASS":" FAIL"));}};
class Widget final:public CGUITextureGL {
public:
 explicit Widget(const CTextureInfo& info):CGUITextureGL(4,4,24,24,info){}
 unsigned Frame()const{return m_currentFrame;}int Loop()const{return m_currentLoop;}
 bool Normal(unsigned n)const{return m_isAllocated==NORMAL&&m_texture.size()==n&&m_texture.m_width==3&&m_texture.m_height==2;}
 bool Failed()const{return (m_isAllocated==NORMAL_FAILED||m_isAllocated==LARGE_FAILED)&&!m_texture.size()&&!m_diffuse.size();}
 bool Cleared()const{return m_isAllocated==NO&&!m_texture.size()&&!m_diffuse.size()&&m_currentFrame==0&&m_currentLoop==0;}
 void Nearest(){for(auto& t:m_texture.m_textures)t->SetScalingMethod(TEXTURE_SCALING::NEAREST);for(auto& t:m_diffuse.m_textures)t->SetScalingMethod(TEXTURE_SCALING::NEAREST);}
 bool SameDiffuse()const{return m_texture.size()==1&&m_diffuse.size()==1&&m_texture.m_textures[0]==m_diffuse.m_textures[0]&&m_texture.m_textures[0].use_count()==3;}
 GLuint Id(){if(m_currentFrame>=m_texture.size())return 0;m_texture.m_textures[m_currentFrame]->BindToUnit(0);GLint id=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&id);return static_cast<GLuint>(id);}
 unsigned begins=0,draws=0,ends=0;
 void ResetCounts(){begins=draws=ends=0;}
protected:
 void Begin(UTILS::COLOR::Color color)override{++begins;CGUITextureGL::Begin(color);}
 void Draw(float* x,float* y,float* z,const CRect& t,const CRect& d,int orientation)override{++draws;CGUITextureGL::Draw(x,y,z,t,d,orientation);}
 void End()override{++ends;CGUITextureGL::End();}
};
bool near(const Color& actual,const Color& want){for(unsigned i=0;i<4;i++)if(std::abs(int(actual[i])-int(want[i]))>3)return false;return true;}
void clear(){glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glClearColor(.1f,.2f,.3f,.4f);glClear(GL_COLOR_BUFFER_BIT);}
bool render(Test& t,Widget& v,unsigned phase,bool secondFrame,bool diffuse,GLuint& id){
 clear();v.ResetCounts();v.Render();glFinish();id=v.Id();
 constexpr std::array<GLushort,6> indices{{0,1,2,2,3,0}};
 bool ok=id&&glIsTexture(id)==GL_TRUE&&v.begins==1&&v.draws==1&&v.ends==1&&v.GateVertexCount()==4&&v.GateIndices().size()==6&&std::equal(indices.begin(),indices.end(),v.GateIndices().begin());
 const unsigned mode=static_cast<unsigned>(kodi_texture_platform::LastShaderMode());ok=ok&&mode==(diffuse?3u:2u);
 constexpr std::array<int,8> xs{8,16,24,8,16,24,1,30},ys{8,8,8,24,24,24,1,30};
 for(unsigned i=0;i<8;i++){Color got{},want=i<6?(secondFrame?second:edge)[i]:Color{26,51,77,102};
   if(diffuse&&i<6)for(unsigned ch=0;ch<3;ch++)want[ch]=static_cast<unsigned char>(std::lround(want[ch]*want[ch]/255.0));
   glReadPixels(xs[i],ys[i],1,1,GL_RGBA,GL_UNSIGNED_BYTE,got.data());ok=near(got,want)&&ok;
   char b[160];std::snprintf(b,sizeof(b),"KODI_GUI_CONTROL_PIXEL phase=%u xy=%d,%d got=%u,%u,%u,%u",phase,xs[i],ys[i],unsigned(got[0]),unsigned(got[1]),unsigned(got[2]),unsigned(got[3]));t.out(b);}
 return ok;
}
bool hidden(Test& t,Widget& v,const char* kind){
 clear();v.ResetCounts();v.Render();glFinish();Color got{};glReadPixels(16,16,1,1,GL_RGBA,GL_UNSIGNED_BYTE,got.data());
 char b[160];std::snprintf(b,sizeof(b),"KODI_GUI_CONTROL_HIDDEN kind=%s begin=%u draw=%u end=%u got=%u,%u,%u,%u",kind,v.begins,v.draws,v.ends,unsigned(got[0]),unsigned(got[1]),unsigned(got[2]),unsigned(got[3]));t.out(b);
 return !v.begins&&!v.draws&&!v.ends&&near(got,{26,51,77,102});
}
}
bool Run(GLuint fbo,const std::string& path,kodi_xbt_probe::Output out){
 CServiceBroker::CreateLogging();const bool prior=kodi_gui_manager_local::Run(fbo,path,out);Test t{out};out("KODI_GUI_CONTROL_START provider=actual_local_manager");
 {
  CGraphicContext context;kodi_real_shader_platform::Inputs inputs(context,32);
  CGLShader solid("gl_shader_vert_default.glsl","gl_shader_frag_default.glsl",""),textured("gl_shader_frag_texture.glsl",""),noBlend("gl_shader_frag_texture_noblend.glsl",""),multi("gl_shader_frag_multi.glsl","");
  kodi_texture_platform::Scope scope(context,solid,textured,&noBlend,&multi);RESOLUTION_INFO resolution(32,32,1.f,"FBO 32x32");kodi_texture_platform::ResolutionScope res(resolution);
  CGUITextureManager m;kodi_gui_local_control::Scope localScope(m);const unsigned errors=kodi_shader_platform::ErrorCount();
  std::array<CGLShader*,4> shaders{{&solid,&textured,&noBlend,&multi}};bool shaderOk=true;for(auto* s:shaders)shaderOk=s->CompileAndLink()&&s->OK()&&shaderOk;
  GLuint vao=0;glGenVertexArrays(1,&vao);glBindVertexArray(vao);t.check("shaders",shaderOk&&vao!=0);
  glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,32,32);glMatrixProject.Clear();glMatrixModview.Clear();glMatrixProject->LoadIdentity();glMatrixProject->Ortho2D(0,32,0,32);glMatrixModview->LoadIdentity();glMatrixProject.Load();glMatrixModview.Load();
  t.check("manager_open",m.OpenLocalBundle(path+"/gui-manager.xbt"));
  Widget animation(CTextureInfo("textures/pulse.gif"));
  t.check("alloc_first",animation.Process(1000)&&animation.Normal(2)&&animation.Frame()==0&&animation.Loop()==0);animation.Nearest();
  GLuint first=0,secondId=0,reused=0,raw=0,diff=0;
  t.check("frame0_gpu",render(t,animation,0,false,false,first));
  t.check("before_delay",!animation.Process(1074)&&animation.Frame()==0);
  t.check("frame1",animation.Process(1075)&&animation.Frame()==1&&animation.Loop()==0);
  t.check("frame1_gpu",render(t,animation,1,true,false,secondId)&&first!=secondId);
  t.check("loop1",animation.Process(1200)&&animation.Frame()==0&&animation.Loop()==1);
  t.check("loop1_gpu",render(t,animation,2,false,false,reused)&&reused==first);
  const bool step=animation.Process(1275)&&animation.Frame()==1&&animation.Process(1400)&&animation.Frame()==0&&animation.Loop()==2&&animation.Process(1475)&&animation.Frame()==1;
  t.check("last_frame",step&&animation.Loop()==2);
  t.check("last_gpu",render(t,animation,3,true,false,reused)&&reused==secondId);
  t.check("finite_stop",!animation.Process(1600)&&animation.Frame()==1&&animation.Loop()==2);
  t.check("filename_change",animation.SetFileName("textures/edge.png")&&animation.Cleared());
  t.check("raw_alloc",animation.Process(1700)&&animation.Normal(1));animation.Nearest();
  t.check("raw_gpu",render(t,animation,4,false,false,raw));
  animation.DynamicResourceAlloc(true);t.check("hide",animation.SetVisible(false));animation.Process(1800);
  t.check("hidden_free",animation.Cleared()&&m.GetMemoryUsage()==0&&hidden(t,animation,"dynamic"));
  t.check("show",animation.SetVisible(true)&&animation.Process(1900)&&animation.Normal(1)&&animation.Id()==raw);
  animation.FreeResources(true);m.FreeUnusedTextures(0);
  t.check("old_deferred",kodi_texture_platform::PendingReleases()==3&&glIsTexture(first)==GL_TRUE&&glIsTexture(secondId)==GL_TRUE&&glIsTexture(raw)==GL_TRUE);
  kodi_texture_platform::FlushReleases();t.check("old_freed",kodi_texture_platform::PendingReleases()==0&&glIsTexture(first)==GL_FALSE&&glIsTexture(secondId)==GL_FALSE&&glIsTexture(raw)==GL_FALSE);
  CTextureInfo info("textures/edge.png");info.diffuse="textures/edge.png";Widget diffuse(info);
  t.check("diffuse_alloc",diffuse.Process(2000)&&diffuse.Normal(1)&&diffuse.SameDiffuse());diffuse.Nearest();
  t.check("diffuse_gpu",render(t,diffuse,5,false,true,diff));
  t.check("missing_change",diffuse.SetFileName("textures/missing.png")&&diffuse.Cleared());diffuse.Process(2100);
  t.check("missing_failed",diffuse.Failed()&&hidden(t,diffuse,"missing"));diffuse.FreeResources(true);m.FreeUnusedTextures(0);
  t.check("diffuse_deferred",kodi_texture_platform::PendingReleases()==1&&glIsTexture(diff)==GL_TRUE);kodi_texture_platform::FlushReleases();
  t.check("diffuse_freed",kodi_texture_platform::PendingReleases()==0&&glIsTexture(diff)==GL_FALSE);
  CTextureInfo large("unsupported://fixture");large.useLarge=true;Widget unsupported(large);unsupported.Process(2200);
  t.check("large_fail_closed",unsupported.Failed()&&hidden(t,unsupported,"large"));unsupported.FreeResources(true);
  m.Cleanup();t.check("manager_cleanup",m.GetMemoryUsage()==0&&kodi_texture_platform::PendingReleases()==0);
  bool freed=true;for(auto* s:shaders){auto id=s->ProgramHandle();s->Free();freed=freed&&id&&!s->OK()&&glIsProgram(id)==GL_FALSE;}
  glBindVertexArray(0);glDeleteVertexArrays(1,&vao);glDisable(GL_BLEND);kodi_shader_platform::VerifyGLState();t.check("shader_cleanup",freed&&kodi_texture_platform::ShaderOK()&&kodi_shader_platform::ErrorCount()==errors);
 }
 const bool widgets=prior&&t.fails==0&&t.checks==29;
 char b[120];std::snprintf(b,sizeof(b),"KODI_GUI_CONTROL_RESULT checks=%u failure=%u",t.checks,t.fails);out(b);out(widgets?"KODI_GUI_CONTROL_PASS":"KODI_GUI_CONTROL_FAIL");
 // Una sola vita CLog per widget, immagine e route originale.
 const bool image=widgets&&kodi_gui_image_local::Run(fbo,path,out);
 CServiceBroker::DestroyLogging();spdlog::shutdown();return widgets&&image;
}
}
