// SPDX-License-Identifier: GPL-2.0-or-later
#include "gui_manager_probe.hpp"
#include "bundle_probe.hpp"
#include "texture_platform.hpp"
#include "real_shader_platform.hpp"
#include "shader_platform.hpp"
#include "rendering/MatrixGL.h"
#include "guilib/TextureManager.h"
#include "guilib/TextureBundle.h"
#include "guilib/XBTFReader.h"
#include "filesystem/XbtManager.h"
#include "URL.h"
#include "ServiceBroker.h"
#include "kodi_clog_original.h"
#include <array>
#include <cstdio>
#include <cstdlib>
namespace kodi_gui_manager_local {
namespace {
using Color=std::array<unsigned char,4>;
struct Test {
  kodi_xbt_probe::Output out;unsigned checks=0,fails=0;
  void check(const std::string& n,bool ok){++checks;fails+=!ok;out("KODI_GUI_MANAGER_CHECK "+n+(ok?" PASS":" FAIL"));}
};
bool near(const Color& a,const Color& b){for(unsigned i=0;i<4;i++)if(std::abs(int(a[i])-int(b[i]))>3)return false;return true;}
bool render(Test& t,GLuint fbo,unsigned phase,CTexture* texture,GLuint& id){
  if(!texture||texture->GetWidth()!=3||texture->GetHeight()!=2||texture->GetTextureWidth()!=16||texture->GetTextureHeight()!=2||texture->GetPitch()!=64||!texture->GetPixels())return false;
  texture->SetScalingMethod(TEXTURE_SCALING::NEAREST);texture->SetCacheMemory(true);texture->LoadToGPU();texture->BindToUnit(0);GLint bound=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&bound);id=static_cast<GLuint>(bound);
  bool ok=bound>0&&glIsTexture(id)==GL_TRUE;
  glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,32,32);glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glClearColor(.1f,.2f,.3f,.4f);glClear(GL_COLOR_BUFFER_BIT);
  glMatrixProject.Clear();glMatrixModview.Clear();glMatrixProject->LoadIdentity();glMatrixModview->LoadIdentity();glMatrixProject.Load();glMatrixModview.Load();
  const CRect uv(0,0,1,1);kodi_texture_platform::DrawQuadOriginalBody(CRect(-.75f,-.75f,.75f,.75f),0xffffffff,texture,&uv);kodi_texture_platform::DrawQuadOriginalBody(CRect(-1.f,-1.f,-.75f,-.75f),0xff00ff00,nullptr,nullptr);glFinish();
  constexpr std::array<int,8> xs{8,16,24,8,16,24,1,30},ys{8,8,8,24,24,24,1,30};
  const Color row0=phase==2?Color{90,12,78,255}:Color{220,90,30,255},row1=phase==2?Color{210,30,180,255}:Color{30,180,210,255};
  for(unsigned i=0;i<8;i++){Color got{};glReadPixels(xs[i],ys[i],1,1,GL_RGBA,GL_UNSIGNED_BYTE,got.data());const Color want=i<3?row0:(i<6?row1:(i==6?Color{0,255,0,255}:Color{26,51,77,102}));ok=near(got,want)&&ok;
    char b[160];std::snprintf(b,sizeof(b),"KODI_GUI_MANAGER_PIXEL phase=%u xy=%d,%d got=%u,%u,%u,%u",phase,xs[i],ys[i],unsigned(got[0]),unsigned(got[1]),unsigned(got[2]),unsigned(got[3]));t.out(b);}
  return ok;
}
void wrapper(Test& t,const std::string& path){
  CTextureBundle b;t.check("wrapper_closed",!b.HasFile("textures/edge.png")&&b.GetTexturesFromPath("textures").empty());t.check("wrapper_open",b.OpenLocalBundle(path+"/gui-valid.xbt"));t.check("wrapper_normalized",b.HasFile("  TEXTURES\\EDGE.PNG  ")&&!b.HasFile("textures/missing.png"));
  const std::vector<std::string> files{"textures/edge.png","textures/empty.png","textures/pulse.png","textures/stripes.png"};
  t.check("wrapper_list",b.GetTexturesFromPath("  TeXtUrEs\\  ")==files&&b.GetTexturesFromPath("unsupported://fixture").empty());
  auto packed=b.LoadTexture("textures/stripes.png");t.check("wrapper_packed",packed&&packed->texture&&packed->width==8&&packed->height==8&&packed->texture->GetPixels());
  auto anim=b.LoadAnim("textures/pulse.png");t.check("wrapper_anim",anim&&anim->loops==3&&anim->textures.size()==2&&anim->textures[0].second==75&&anim->textures[1].second==125&&anim->textures[0].first&&anim->textures[1].first);
  packed.reset();anim.reset();b.Close();t.check("wrapper_close",!b.HasFile("textures/edge.png")&&kodi_texture_platform::PendingReleases()==0);
}
void manager(Test& t,GLuint fbo,const std::string& path){
  CGUITextureManager m;const std::string good=path+"/gui-manager.xbt",name="textures/edge.png",animName="textures/pulse.gif";
  t.check("manager_open",m.OpenLocalBundle(good));std::string found;int bid=-1,size=-1;
  t.check("manager_bundle_lookup",m.HasTexture(name,&found,&bid,&size)&&found==name&&bid==1&&size==0);
  t.check("manager_list",m.GetBundledTexturesFromPath("textures")==std::vector<std::string>{name,animName});
  t.check("manager_missing",m.Load("textures/missing.png",true).size()==0);
  const auto& raw=m.Load(name,true);const bool meta=raw.size()==1&&raw.m_width==3&&raw.m_height==2&&raw.m_loops==0&&raw.m_delays==std::vector<int>{100}&&raw.m_textures[0];
  t.check("manager_raw_metadata",meta&&m.GetMemoryUsage()>128);
  std::shared_ptr<CTexture> owner=meta?raw.m_textures[0]:nullptr;GLuint id=0;
  t.check("manager_raw_gpu",render(t,fbo,0,owner.get(),id));
  const auto& same=m.Load(name,true);t.check("manager_cache_hit",&raw==&same&&same.size()==1&&same.m_textures[0]==owner&&owner.use_count()==2);
  t.check("manager_active_lookup",m.HasTexture(name,&found,&bid,&size)&&size==1);
  t.check("manager_active_open_reject",!m.OpenLocalBundle(good));
  m.ReleaseTexture(name);t.check("manager_first_release",m.GetMemoryUsage()>0&&glIsTexture(id)==GL_TRUE);
  m.ReleaseTexture(name);t.check("manager_unused_move",m.GetMemoryUsage()==0&&glIsTexture(id)==GL_TRUE&&owner.use_count()==2);
  t.check("manager_unused_open_reject",!m.OpenLocalBundle(good));
  const auto& revived=m.Load(name,true);t.check("manager_reuse",&revived==&raw&&revived.size()==1&&revived.m_textures[0]==owner&&m.GetMemoryUsage()>0);
  if(owner)owner->BindToUnit(0);
  GLint bound=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&bound);t.check("manager_gpu_reuse",id!=0&&static_cast<GLuint>(bound)==id&&glIsTexture(id)==GL_TRUE);
  m.ReleaseTexture(name,true);m.FreeUnusedTextures(0);t.check("manager_retained_external",owner&&owner.use_count()==1&&glIsTexture(id)==GL_TRUE&&kodi_texture_platform::PendingReleases()==0);
  owner.reset();t.check("manager_deferred",kodi_texture_platform::PendingReleases()==1&&glIsTexture(id)==GL_TRUE);kodi_texture_platform::FlushReleases();t.check("manager_gpu_freed",kodi_texture_platform::PendingReleases()==0&&glIsTexture(id)==GL_FALSE);
  const auto& anim=m.Load(animName,true);const bool am=anim.size()==2&&anim.m_width==3&&anim.m_height==2&&anim.m_loops==3&&anim.m_delays==std::vector<int>{75,125}&&anim.m_textures[0]&&anim.m_textures[1]&&anim.m_textures[0]->HasAlpha()&&!anim.m_textures[1]->HasAlpha();
  t.check("manager_anim_metadata",am&&m.GetMemoryUsage()>256);GLuint ids[2]{};
  t.check("manager_anim0_gpu",render(t,fbo,1,am?anim.m_textures[0].get():nullptr,ids[0]));
  t.check("manager_anim1_gpu",render(t,fbo,2,am?anim.m_textures[1].get():nullptr,ids[1]));
  m.ReleaseTexture(animName,true);m.FreeUnusedTextures(0);t.check("manager_anim_deferred",ids[0]&&ids[1]&&ids[0]!=ids[1]&&glIsTexture(ids[0])==GL_TRUE&&glIsTexture(ids[1])==GL_TRUE&&kodi_texture_platform::PendingReleases()==2);
  kodi_texture_platform::FlushReleases();t.check("manager_anim_freed",kodi_texture_platform::PendingReleases()==0&&glIsTexture(ids[0])==GL_FALSE&&glIsTexture(ids[1])==GL_FALSE);
  // Coda hardware originale del manager, distinta dal provider già verificato.
  GLuint direct=0;glGenTextures(1,&direct);glBindTexture(GL_TEXTURE_2D,direct);t.check("manager_direct_hw",direct&&glIsTexture(direct)==GL_TRUE);m.ReleaseHwTexture(direct);m.FreeUnusedTextures(0);t.check("manager_direct_hw_freed",glIsTexture(direct)==GL_FALSE);
  m.Flush();m.Cleanup();t.check("manager_cleanup",m.GetMemoryUsage()==0&&m.GetBundledTexturesFromPath("textures").empty()&&kodi_texture_platform::PendingReleases()==0);
}
}
bool Run(GLuint fbo,const std::string& path,kodi_xbt_probe::Output out){
  // Una sola vita del CLog per entrambi i gate; il registry spdlog non viene ricreato.
  CServiceBroker::CreateLogging();
  const bool prior=kodi_local_bundle::Run(fbo,path,out);
  Test t{out};out("KODI_GUI_MANAGER_START provider=actual_GX2GL_XBT");
  {
    CGraphicContext context;kodi_real_shader_platform::Inputs inputs(context,32);CGLShader solid("gl_shader_vert_default.glsl","gl_shader_frag_default.glsl",""),textured("gl_shader_frag_texture.glsl","");kodi_texture_platform::Scope scope(context,solid,textured);
    const unsigned errors=kodi_shader_platform::ErrorCount();GLuint vao=0;glGenVertexArrays(1,&vao);glBindVertexArray(vao);t.check("shaders",solid.CompileAndLink()&&textured.CompileAndLink()&&solid.OK()&&textured.OK()&&vao!=0);
    wrapper(t,path);manager(t,fbo,path);
    const GLuint sp=solid.ProgramHandle(),tp=textured.ProgramHandle();solid.Free();textured.Free();glBindVertexArray(0);glDeleteVertexArrays(1,&vao);glDisable(GL_BLEND);kodi_shader_platform::VerifyGLState();t.check("shader_cleanup",sp&&tp&&!solid.OK()&&!textured.OK()&&glIsProgram(sp)==GL_FALSE&&glIsProgram(tp)==GL_FALSE&&kodi_texture_platform::ShaderOK()&&kodi_shader_platform::ErrorCount()==errors);
  }
  CServiceBroker::DestroyLogging();spdlog::shutdown();
  char b[120];std::snprintf(b,sizeof(b),"KODI_GUI_MANAGER_RESULT checks=%u failure=%u",t.checks,t.fails);out(b);out(prior&&t.fails==0&&t.checks==34?"KODI_GUI_MANAGER_PASS":"KODI_GUI_MANAGER_FAIL");return prior&&t.fails==0&&t.checks==34;
}
}
