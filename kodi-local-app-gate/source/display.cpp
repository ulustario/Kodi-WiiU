// SPDX-License-Identifier: GPL-2.0-or-later
#include "display.hpp"
#include <gl/gl.h>
#include <gx2gl/present.h>
#include <whb/gfx.h>
#include <gx2/surface.h>
#include <coreinit/debug.h>
#include <proc_ui/procui.h>
#include "guilib/Shader.h"
#include "rendering/MatrixGL.h"
#include <cstddef>
#include <functional>
#if defined(KODI_LOCAL_APP_PADDED_SELFTEST)
#include "shader_platform.hpp"
#include <string>
#endif
namespace kodi_local_app {
namespace {
bool Check() {
 GLenum first=glGetError();
 if(first==GL_NO_ERROR)return true;
 OSReport("KODI_LOCAL_APP_DISPLAY_ERROR 0x%x\n",static_cast<unsigned>(first));
 while(glGetError()!=GL_NO_ERROR){}
 return false;
}
struct Vertex {float position[3],uv[2];};
constexpr float cropRight=float(Display::Width)/float(Display::StorageWidth);
constexpr Vertex quad[]={
 {{-1,-1,0},{0,0}},{{1,-1,0},{cropRight,0}},{{-1,1,0},{0,1}},{{1,1,0},{cropRight,1}}
};
#if defined(KODI_LOCAL_APP_PADDED_SELFTEST)
// Mantieni lo stesso campionamento lineare dell'originale: coordinate
// 0..854/896, poi clamp dei centri dei texel attivi. Non campionare il padding.
bool LoadCroppedMirror(Shaders::CShader& shader){
 std::string source;
 if(!kodi_shader_platform::ReadShaderFile("gl_shader_frag_texture_noblend.glsl",source))return false;
 const std::string original="texture(m_samp0, m_cord0.xy)";
 const auto at=source.find(original);
 if(at==std::string::npos||source.find(original,at+original.size())!=std::string::npos)return false;
 source.replace(at,original.size(),
  "texture(m_samp0, vec2(clamp(m_cord0.x, 0.5 / 896.0, 853.5 / 896.0), m_cord0.y))");
 shader.SetSource(source);
 return true;
}
#endif
constexpr GLubyte indices[]={0,1,2,3};
class Program final : public Shaders::CGLSLShaderProgram {
public:
 std::function<bool()> hook;
 void OnCompiledAndLinked() override {}
 bool OnEnabled() override {return hook&&hook();}
 void OnDisabled() override {}
 bool Release(){
  const GLuint old=ProgramHandle(),v=VertexShader()->Handle(),f=PixelShader()->Handle();
  if(OK()){Disable();}
  Free();
  return !OK()&&!ProgramHandle()&&!VertexShader()->Handle()&&!PixelShader()->Handle()&&
    (!old||glIsProgram(old)==GL_FALSE)&&(!v||glIsShader(v)==GL_FALSE)&&(!f||glIsShader(f)==GL_FALSE);
 }
};
}
struct Display::Impl {
 GLuint texture=0,fbo=0,vao=0,vbo=0,ebo=0;
 Program program;
 GLint pos=-1,uv=-1,proj=-1,model=-1,samp=-1;
 bool Initialize(){
  glGenTextures(1,&texture); glBindTexture(GL_TEXTURE_2D,texture);
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
  glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,StorageWidth,Height,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
  glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);
  glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,texture,0);
  if(!texture||!fbo||glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE||!Check())return false;
  glGenVertexArrays(1,&vao);glBindVertexArray(vao);
  glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);
  glBufferData(GL_ARRAY_BUFFER,sizeof(quad),quad,GL_STATIC_DRAW);
  glGenBuffers(1,&ebo);glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,ebo);
  glBufferData(GL_ELEMENT_ARRAY_BUFFER,sizeof(indices),indices,GL_STATIC_DRAW);
  if(!vao||!vbo||!ebo||!Check())return false;
  if(!program.VertexShader()->LoadSource("gl_shader_vert.glsl")||
#if defined(KODI_LOCAL_APP_PADDED_SELFTEST)
     !LoadCroppedMirror(*program.PixelShader())||
#else
     !program.PixelShader()->LoadSource("gl_shader_frag_texture_noblend.glsl")||
#endif
     !program.CompileAndLink()||!program.OK())return false;
  auto p=program.ProgramHandle();
  pos=glGetAttribLocation(p,"m_attrpos");uv=glGetAttribLocation(p,"m_attrcord0");
  proj=glGetUniformLocation(p,"m_proj");model=glGetUniformLocation(p,"m_model");samp=glGetUniformLocation(p,"m_samp0");
  glBindFramebuffer(GL_FRAMEBUFFER,0);
  return pos>=0&&uv>=0&&proj>=0&&model>=0&&samp>=0&&Check();
 }
 bool Draw(){
  if(!ProcUIInForeground())return false;
  auto tv=WHBGfxGetTVColourBuffer();
  if(!tv||!tv->surface.width||!tv->surface.height)return false;
  int w=static_cast<int>(tv->surface.width),h=static_cast<int>(tv->surface.height);
  int dw=w,dh=w*Height/Width;
  if(dh>h){dh=h;dw=h*Width/Height;}
  if(dw<=0||dh<=0)return false;
  glBindFramebuffer(GL_FRAMEBUFFER,0);glViewport(0,0,w,h);
  glDisable(GL_SCISSOR_TEST);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);
  glClearColor(0,0,0,1);glClear(GL_COLOR_BUFFER_BIT);
  glViewport((w-dw)/2,(h-dh)/2,dw,dh);
#if defined(KODI_LOCAL_APP_PADDED_SELFTEST)
  glScissor((w-dw)/2,(h-dh)/2,dw,dh);glEnable(GL_SCISSOR_TEST);
  GLint clip[4]{};
  glGetIntegerv(GL_SCISSOR_BOX,clip);
  const bool clipped=glIsEnabled(GL_SCISSOR_TEST)&&clip[0]==(w-dw)/2&&clip[1]==(h-dh)/2&&clip[2]==dw&&clip[3]==dh;
  if(!clipped||!Check()){glDisable(GL_SCISSOR_TEST);return false;}
  OSReport("KODI_APP_PADDED_MIRROR logical=854x480 storage=896x480 clip=%d,%d,%d,%d crop=854/896 clamp=1\n",clip[0],clip[1],clip[2],clip[3]);
#endif
  program.hook=[&](){
   glBindVertexArray(vao);glBindBuffer(GL_ARRAY_BUFFER,vbo);
   glBindBuffer(GL_ELEMENT_ARRAY_BUFFER,ebo);
   glEnableVertexAttribArray(pos);glVertexAttribPointer(pos,3,GL_FLOAT,GL_FALSE,sizeof(Vertex),reinterpret_cast<void*>(offsetof(Vertex,position)));
   glEnableVertexAttribArray(uv);glVertexAttribPointer(uv,2,GL_FLOAT,GL_FALSE,sizeof(Vertex),reinterpret_cast<void*>(offsetof(Vertex,uv)));
   CMatrixGL identity;identity.LoadIdentity();
   glUniformMatrix4fv(proj,1,GL_FALSE,identity);glUniformMatrix4fv(model,1,GL_FALSE,identity);
   glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);glUniform1i(samp,0);
   return Check();
  };
  bool ok=program.Enable();
  program.hook={};
  if(ok){glDrawElements(GL_TRIANGLE_STRIP,4,GL_UNSIGNED_BYTE,nullptr);glFinish();ok=Check();}
  glDisableVertexAttribArray(pos);glDisableVertexAttribArray(uv);
  program.Disable();
#if defined(KODI_LOCAL_APP_PADDED_SELFTEST)
  glDisable(GL_SCISSOR_TEST);
#endif
  GLint active=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&active);
  const bool clean=Check()&&active==0;
  return ok&&clean&&GX2GL_Present()==0;
 }
 bool Destroy(){
  glUseProgram(0);
  const bool shaderReleased=program.Release();
  glBindFramebuffer(GL_FRAMEBUFFER,0);
  if(fbo)glDeleteFramebuffers(1,&fbo);
  if(texture)glDeleteTextures(1,&texture);
  if(vao)glDeleteVertexArrays(1,&vao);
  const GLuint buffers[]={vbo,ebo};glDeleteBuffers(2,buffers);
  const bool clean=shaderReleased&&!program.OK()&&!program.ProgramHandle()&&
   (!texture||glIsTexture(texture)==GL_FALSE)&&(!fbo||glIsFramebuffer(fbo)==GL_FALSE)&&Check();
  fbo=texture=vao=vbo=ebo=0;return clean;
 }
};
Display::Display()=default;
Display::~Display() {if(m_impl&&ProcUIInForeground())m_impl->Destroy();}
bool Display::Start(){
 if(m_impl)return false;
 auto p=std::make_unique<Impl>();
 if(!p->Initialize()||GX2GL_SetAutomaticDRCEnabled(1)!=0){p->Destroy();return false;}
 m_impl=std::move(p);return true;
}
unsigned Display::Framebuffer() const{return m_impl?m_impl->fbo:0;}
bool Display::Present(){return m_impl&&m_impl->Draw();}
bool Display::Stop(){if(!m_impl)return false;const bool ok=ProcUIInForeground()&&m_impl->Destroy();m_impl.reset();return ok;}
}
