// SPDX-License-Identifier: GPL-2.0-or-later
#include "bundle_probe.hpp"
#include "texture_platform.hpp"
#include "real_shader_platform.hpp"
#include "shader_platform.hpp"
#include "rendering/MatrixGL.h"
#include "guilib/TextureBundleXBT.h"
#include "guilib/XBTFReader.h"
#include "filesystem/XbtManager.h"
#include "URL.h"
#include "ServiceBroker.h"
#include "kodi_clog_original.h"
#include "unpack_probe.hpp"
#include "manager_probe.hpp"
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
namespace kodi_local_bundle {
namespace {
using Color=std::array<unsigned char,4>;
constexpr std::array<Color,6> edge{{{{31,13,7,255}},{{96,160,224,255}},{{220,90,30,255}},{{200,20,90,255}},{{50,210,110,255}},{{30,180,210,255}}}};
constexpr std::array<Color,6> second{{{{12,34,56,255}},{{78,90,12,255}},{{90,12,78,255}},{{120,66,33,255}},{{60,110,220,255}},{{210,30,180,255}}}};
constexpr std::array<Color,4> stripes{{{{255,0,0,255}},{{0,255,0,255}},{{0,0,255,255}},{{255,255,255,255}}}};
struct Test {
  kodi_xbt_probe::Output out;
  unsigned checks=0,fails=0;
  void check(const std::string& n,bool ok){++checks;fails+=!ok;out("KODI_LOCAL_BUNDLE_CHECK "+n+(ok?" PASS":" FAIL"));}
};
bool near(const Color& actual,const Color& want){for(unsigned i=0;i<4;i++)if(std::abs(int(actual[i])-int(want[i]))>3)return false;return true;}
Color expected(unsigned phase,unsigned x,unsigned y){return phase==1?stripes[std::min(x,7u)%4]:(phase==3?second:edge)[y*3+std::min(x,2u)];}
bool draw(Test& t,GLuint fbo,unsigned phase,CTexture* texture){
  const unsigned w=phase==1?8:3,h=phase==1?8:2;
  bool layout=texture&&texture->GetWidth()==w&&texture->GetHeight()==h&&texture->GetOriginalWidth()==w&&texture->GetOriginalHeight()==h&&texture->GetTextureWidth()==16&&texture->GetTextureHeight()==h&&texture->GetPitch()==64&&texture->GetPixels()&&texture->HasAlpha()==(phase!=3);
  auto pixels=layout?texture->GetPixels():nullptr;
  bool padded=layout&&(reinterpret_cast<std::uintptr_t>(pixels)&31u)==0;
  if(padded)for(unsigned y=0;y<h;y++)for(unsigned x=0;x<16;x++){auto c=expected(phase,x,y);Color bgra{c[2],c[1],c[0],c[3]};padded=std::memcmp(pixels+y*64+x*4,bgra.data(),4)==0&&padded;}
  char line[256];std::snprintf(line,sizeof(line),"KODI_LOCAL_BUNDLE_LAYOUT phase=%u width=%u height=%u physical=%u,%u pitch=%u alpha=%u padding=%u",phase,texture?texture->GetWidth():0,texture?texture->GetHeight():0,texture?texture->GetTextureWidth():0,texture?texture->GetTextureHeight():0,texture?texture->GetPitch():0,unsigned(texture&&texture->HasAlpha()),unsigned(padded));t.out(line);
  if(!padded)return false;
  texture->SetScalingMethod(TEXTURE_SCALING::NEAREST);texture->SetCacheMemory(true);texture->LoadToGPU();texture->BindToUnit(0);
  GLint id=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&id);const bool retained=id>0&&glIsTexture(static_cast<GLuint>(id))==GL_TRUE&&texture->GetPixels()==pixels;
  texture->SetCacheMemory(false);texture->LoadToGPU();texture->BindToUnit(0);
  GLint same=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&same);const bool released=texture->GetPixels()==nullptr&&same==id&&id>0&&glIsTexture(static_cast<GLuint>(id))==GL_TRUE;
  glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,32,32);glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glClearColor(.1f,.2f,.3f,.4f);glClear(GL_COLOR_BUFFER_BIT);
  glMatrixProject.Clear();glMatrixModview.Clear();glMatrixProject->LoadIdentity();glMatrixModview->LoadIdentity();glMatrixProject.Load();glMatrixModview.Load();
  const CRect uv(0,0,phase==1?.5f:1.f,1.f);
  kodi_texture_platform::DrawQuadOriginalBody(CRect(-.75f,-.75f,.75f,.75f),0xffffffff,texture,&uv);
  kodi_texture_platform::DrawQuadOriginalBody(CRect(-1.f,-1.f,-.75f,-.75f),0xff00ff00,nullptr,nullptr);glFinish();
  bool roi=true;constexpr std::array<int,8> xs{8,16,24,8,16,24,1,30},ys{8,8,8,24,24,24,1,30},sx{5,8,11,14,17,20,23,26};
  for(unsigned i=0;i<8;i++){const int x=phase==1?sx[i]:xs[i],y=phase==1?16:ys[i];Color got{};glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,got.data());Color want=phase==1?stripes[i%4]:(i<6?expected(phase,2,i/3):(i==6?Color{0,255,0,255}:Color{26,51,77,102}));roi=near(got,want)&&roi;
    std::snprintf(line,sizeof(line),"KODI_LOCAL_BUNDLE_PIXEL phase=%u xy=%d,%d got=%u,%u,%u,%u",phase,x,y,unsigned(got[0]),unsigned(got[1]),unsigned(got[2]),unsigned(got[3]));t.out(line);}
  std::snprintf(line,sizeof(line),"KODI_LOCAL_BUNDLE_UPLOAD phase=%u retained=%u released=%u roi=%u",phase,unsigned(retained),unsigned(released),unsigned(roi));t.out(line);return retained&&released&&roi;
}
bool destroy(std::unique_ptr<CTexture>& texture){if(!texture)return false;texture->BindToUnit(0);GLint id=0;glGetIntegerv(GL_TEXTURE_BINDING_2D,&id);texture.reset();bool pending=id>0&&kodi_texture_platform::PendingReleases()==1&&glIsTexture(static_cast<GLuint>(id))==GL_TRUE;kodi_texture_platform::FlushReleases();return pending&&kodi_texture_platform::PendingReleases()==0&&glIsTexture(static_cast<GLuint>(id))==GL_FALSE;}
bool local(Test& t,GLuint fbo,const std::string& path){
  CGraphicContext context;kodi_real_shader_platform::Inputs inputs(context,32);CGLShader solid("gl_shader_vert_default.glsl","gl_shader_frag_default.glsl",""),textured("gl_shader_frag_texture.glsl","");kodi_texture_platform::Scope scope(context,solid,textured);
  const unsigned errors=kodi_shader_platform::ErrorCount();const bool shaders=solid.CompileAndLink()&&textured.CompileAndLink()&&solid.OK()&&textured.OK();GLuint vao=0;glGenVertexArrays(1,&vao);glBindVertexArray(vao);t.check("shaders",shaders&&vao!=0);
  CTextureBundleXBT bundle;t.check("not_open",!bundle.LoadTexture("textures/edge.png")&&!bundle.LoadAnim("textures/pulse.png"));CTextureBundleXBT theme(true);t.check("theme_rejected",!theme.OpenLocalBundle(path+"/gui-valid.xbt"));t.check("scheme_rejected",!bundle.OpenLocalBundle("unsupported://fixture"));
  const std::string good=path+"/gui-valid.xbt";t.check("open_valid",bundle.OpenLocalBundle(good));CURL url;url.SetFileName(good);std::shared_ptr<CXBTFReader> retained;t.check("shared_owner",XFILE::CXbtManager::GetInstance().GetReader(url,retained)&&retained&&retained.use_count()==3&&retained->IsOpen());
  auto raw=bundle.LoadTexture("  TEXTURES\\EDGE.PNG  ");t.check("raw_metadata",raw&&raw->width==3&&raw->height==2&&raw->texture);t.check("raw_gpu",draw(t,fbo,0,raw?raw->texture.get():nullptr));t.check("raw_release",raw&&destroy(raw->texture));
  auto packed=bundle.LoadTexture("textures/stripes.png");t.check("packed_metadata",packed&&packed->width==8&&packed->height==8&&packed->texture);t.check("packed_gpu",draw(t,fbo,1,packed?packed->texture.get():nullptr));t.check("packed_release",packed&&destroy(packed->texture));
  auto anim=bundle.LoadAnim("TEXTURES/PULSE.PNG");const bool metadata=anim&&anim->width==3&&anim->height==2&&anim->loops==3&&anim->textures.size()==2&&anim->textures[0].second==75&&anim->textures[1].second==125&&anim->textures[0].first&&anim->textures[1].first;t.check("animation_metadata",metadata);
  for(unsigned i=0;i<2;i++){t.check("animation"+std::to_string(i)+"_gpu",draw(t,fbo,i+2,metadata?anim->textures[i].first.get():nullptr));t.check("animation"+std::to_string(i)+"_release",metadata&&destroy(anim->textures[i].first));}
  t.check("missing_empty",!bundle.LoadTexture("textures/missing.png")&&!bundle.LoadTexture("textures/empty.png")&&!bundle.LoadAnim("textures/empty.png"));bundle.CloseBundle();t.check("close_retained",retained&&!retained->IsOpen()&&retained.use_count()==2&&!bundle.LoadTexture("textures/edge.png"));
  t.check("open_invalid",bundle.OpenLocalBundle(path+"/gui-invalid.xbt"));for(const char* name:{"short","huge","dxt","duration","lzo-bad"})t.check(std::string("reject_")+name,!bundle.LoadTexture("textures/"+std::string(name)+".png"));
  t.check("reject_loops",!bundle.LoadAnim("textures/loops.png"));t.check("reject_anim_bad",!bundle.LoadAnim("textures/anim-bad.png")&&kodi_texture_platform::PendingReleases()==0);t.check("reject_wrapped",!bundle.OpenLocalBundle(path+"/gui-wrapped.xbt"));
  t.check("reopen",bundle.OpenLocalBundle(good));std::shared_ptr<CXBTFReader> newReader;t.check("new_owner",XFILE::CXbtManager::GetInstance().GetReader(url,newReader)&&newReader&&newReader!=retained&&newReader.use_count()==3);
  auto recover=bundle.LoadTexture("textures/edge.png");t.check("recover_pixels",recover&&recover->texture&&recover->texture->GetPixels()&&recover->width==3&&recover->height==2);recover.reset();bundle.CloseBundle();t.check("close_new_owner",newReader&&!newReader->IsOpen()&&newReader.use_count()==2);bundle.CloseBundle();t.check("close_all",kodi_texture_platform::PendingReleases()==0);
  const GLuint sp=solid.ProgramHandle(),tp=textured.ProgramHandle();solid.Free();textured.Free();glBindVertexArray(0);glDeleteVertexArrays(1,&vao);glDisable(GL_BLEND);kodi_shader_platform::VerifyGLState();t.check("shader_cleanup",sp&&tp&&!solid.OK()&&!textured.OK()&&glIsProgram(sp)==GL_FALSE&&glIsProgram(tp)==GL_FALSE&&kodi_texture_platform::ShaderOK()&&kodi_shader_platform::ErrorCount()==errors);return t.fails==0;
}
}
bool Run(GLuint fbo,const std::string& path,kodi_xbt_probe::Output out){
  CServiceBroker::CreateLogging();out("KODI_XBT_MANAGER_START provider=OSMutex endian=big pointer=32 path=fs:/vol/content/xbt-fixtures");out("KODI_UNPACK_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures");
  const bool oldReader=kodi_xbt_probe::Run(path,out),oldUnpack=kodi_xbt_probe::Unpack(path,out);const bool old=oldReader&&oldUnpack;out(old?"KODI_UNPACK_GATE_PASS rc=0 (lettore e LZO, non GUI completa)":"KODI_UNPACK_GATE_FAIL rc=1 (lettore e LZO, non GUI completa)");
  const bool manager=kodi_xbt_probe::Manager(path,out),prior=old&&manager;out(prior?"KODI_XBT_MANAGER_GATE_PASS rc=0 (bundle locale, non GUI completa)":"KODI_XBT_MANAGER_GATE_FAIL rc=1 (bundle locale, non GUI completa)");
  Test t{out};out("KODI_LOCAL_BUNDLE_START provider=actual_GX2GL_XBT_LZO");const bool ok=local(t,fbo,path);CServiceBroker::DestroyLogging();spdlog::shutdown();
  char b[128];std::snprintf(b,sizeof(b),"KODI_LOCAL_BUNDLE_RESULT checks=%u failure=%u",t.checks,t.fails);out(b);out(ok&&prior?"KODI_LOCAL_BUNDLE_PASS":"KODI_LOCAL_BUNDLE_FAIL");return ok&&prior&&t.checks==34;
}
}
