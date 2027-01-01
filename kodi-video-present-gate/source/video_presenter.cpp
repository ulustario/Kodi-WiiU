// SPDX-License-Identifier: GPL-2.0-or-later
#include "video_presenter.h"
#if defined(__WIIU__)
#include <gl/gl.h>
#else
#define GL_GLEXT_PROTOTYPES 1
#include <GL/glcorearb.h>
// Token storici usati dal helper originale ma rimossi da glcorearb.h.
#define GL_LUMINANCE 0x1909
#define GL_LUMINANCE_ALPHA 0x190A
#define GL_ALPHA 0x1906
#endif
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstddef>
#include "original_video_shaders.hpp"

namespace {
// Profilo ristretto: corpo originale con gli unici membri letti da LoadPlane.
// Non e' l'ABI di CLinuxRendererGL ne' l'intero renderer Kodi.
struct CLinuxRendererGL {
 struct CYuvPlane { GLuint id=0,pbo=0; unsigned texwidth=0,texheight=0; };
 GLenum m_textureTarget=GL_TEXTURE_2D;
 void LoadPlane(CYuvPlane&,int,unsigned,unsigned,int,int,void*);
};
// Il default del helper originale e' irraggiungibile: accettiamo esclusivamente GL_RED.
// In caso di violazione il gate fallisce, invece di simulare un formato GL non provato.
constexpr int LOGERROR=0;
struct CLog { template<class... A> static void Log(A&&...) { std::abort(); } };
namespace KODI::UTILS::GL { int glFormatElementByteCount(GLenum); }
#define HAS_GL 1
// Le due inclusioni contengono i corpi originali byte-identici e verificati al pin.
#include "original_gl_byte_count.inc"
#include "original_load_plane.inc"
#undef HAS_GL
bool ok(){return glGetError()==GL_NO_ERROR;}
GLuint compile(GLenum type,const char* text) {
 GLuint id=glCreateShader(type);
 if(!id)return 0;
 glShaderSource(id,1,&text,nullptr);glCompileShader(id);
 GLint success=0;glGetShaderiv(id,GL_COMPILE_STATUS,&success);
 if(!success){char msg[2048]{};glGetShaderInfoLog(id,sizeof msg,nullptr,msg);std::fprintf(stderr,"KODI_VIDEO shader %s\n",msg);glDeleteShader(id);return 0;}
 return id;
}
struct Vertex {float x,y,z,u,v;};
// L'immagine decodificata ha riga 0 in alto; FBO GL ha y=0 in basso.
constexpr Vertex quad[]={{-1,-1,0,0,1},{1,-1,0,1,1},{-1,1,0,0,0},{1,1,0,1,0}};
constexpr float identity[16]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};
}
namespace kodi_video_present {
bool VideoPresenter::Init(){
 if(program_||vao_||vbo_||!ok())return false;
 GLuint vs=compile(GL_VERTEX_SHADER,vertex),fs=compile(GL_FRAGMENT_SHADER,fragment);
 if(!vs||!fs){if(vs)glDeleteShader(vs);if(fs)glDeleteShader(fs);return false;}
 program_=glCreateProgram();glAttachShader(program_,vs);glAttachShader(program_,fs);glLinkProgram(program_);
 GLint linked=0;glGetProgramiv(program_,GL_LINK_STATUS,&linked);
 if(!linked){char msg[2048]{};glGetProgramInfoLog(program_,sizeof msg,nullptr,msg);std::fprintf(stderr,"KODI_VIDEO link %s\n",msg);}
 glDetachShader(program_,vs);glDetachShader(program_,fs);glDeleteShader(vs);glDeleteShader(fs);
 if(!linked){Shutdown();return false;}
 glGenVertexArrays(1,&vao_);glBindVertexArray(vao_);glGenBuffers(1,&vbo_);glBindBuffer(GL_ARRAY_BUFFER,vbo_);
 glBufferData(GL_ARRAY_BUFFER,sizeof quad,quad,GL_STATIC_DRAW);
 const char* names[]={"m_attrpos","m_attrcordY","m_attrcordU","m_attrcordV"};
 for(unsigned i=0;i<4;i++){GLint loc=glGetAttribLocation(program_,names[i]);if(loc<0){Shutdown();return false;}
  glVertexAttribPointer(loc,i?2:3,GL_FLOAT,GL_FALSE,sizeof(Vertex),reinterpret_cast<const void*>(i?offsetof(Vertex,u):offsetof(Vertex,x)));glEnableVertexAttribArray(loc);}
 glBindBuffer(GL_ARRAY_BUFFER,0);glBindVertexArray(0);
 glGenTextures(3,planes_);
 if(!vao_||!vbo_||!planes_[0]||!planes_[1]||!planes_[2]||!ok()){Shutdown();return false;}
 return true;
}
bool VideoPresenter::Present(const kodi_local_playback::DecodedFrameView& f,unsigned framebuffer,unsigned ow,unsigned oh){
 // Solo YUV420P progressivo, 8 bit, positivo e dimensioni limitate; niente HDR/PBO/NV12.
 if(!program_||!vao_||!framebuffer||!ow||!oh||ow>1920||oh>1080||f.format!=kodi_local_playback::PixelFormat::YUV420P||
  f.width<=0||f.height<=0||f.width>1920||f.height>1080||(f.width&1)||(f.height&1)||f.duration_us<=0||f.pts_us<0||
  (f.source_color_space!=1&&f.source_color_space!=5&&f.source_color_space!=6))return false;
 for(int i=0;i<3;i++){int w=i?f.width/2:f.width;if(!f.plane[i]||f.stride[i]<w||f.stride[i]>16384)return false;}
 for(float v:f.yuv_to_rgb)if(!std::isfinite(v))return false;
 if(!ok())return false;
 glBindFramebuffer(GL_FRAMEBUFFER,framebuffer);
 if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE){glBindFramebuffer(GL_FRAMEBUFFER,0);return false;}
 glViewport(0,0,ow,oh);glDisable(GL_DEPTH_TEST);glDisable(GL_BLEND);glDisable(GL_SCISSOR_TEST);glDisable(GL_CULL_FACE);
 glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
 glPixelStorei(GL_UNPACK_ALIGNMENT,1);
 CLinuxRendererGL renderer;
 for(int i=0;i<3;i++){
  const unsigned w=i?f.width/2:f.width,h=i?f.height/2:f.height;
  glActiveTexture(GL_TEXTURE0+i);glBindTexture(GL_TEXTURE_2D,planes_[i]);
  if(width_!=f.width||height_!=f.height){
   glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
   glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
   glTexImage2D(GL_TEXTURE_2D,0,GL_R8,w,h,0,GL_RED,GL_UNSIGNED_BYTE,nullptr);
  }
  CLinuxRendererGL::CYuvPlane plane{planes_[i],0,w,h};
  // Il corpo Kodi non cambia la sorgente; l'API storica riceve void*.
  renderer.LoadPlane(plane,GL_RED,w,h,f.stride[i],1,const_cast<uint8_t*>(f.plane[i]));
  glBindTexture(GL_TEXTURE_2D,planes_[i]);
 }
 width_=f.width;height_=f.height;
 glPixelStorei(GL_UNPACK_ALIGNMENT,4);
 glUseProgram(program_);
 const char* samplers[]={"m_sampY","m_sampU","m_sampV"};
 for(int i=0;i<3;i++)glUniform1i(glGetUniformLocation(program_,samplers[i]),i);
 glUniformMatrix4fv(glGetUniformLocation(program_,"m_yuvmat"),1,GL_FALSE,f.yuv_to_rgb);
 glUniformMatrix4fv(glGetUniformLocation(program_,"m_proj"),1,GL_FALSE,identity);
 glUniformMatrix4fv(glGetUniformLocation(program_,"m_model"),1,GL_FALSE,identity);
 glUniform1f(glGetUniformLocation(program_,"m_alpha"),1.f);
 glBindVertexArray(vao_);glDrawArrays(GL_TRIANGLE_STRIP,0,4);glFinish();
 glBindVertexArray(0);glUseProgram(0);
 for(int i=2;i>=0;i--){glActiveTexture(GL_TEXTURE0+i);glBindTexture(GL_TEXTURE_2D,0);}
 glBindFramebuffer(GL_FRAMEBUFFER,0);
 return ok();
}
bool VideoPresenter::Shutdown(){
 glFinish();glUseProgram(0);glBindVertexArray(0);glBindBuffer(GL_ARRAY_BUFFER,0);
 if(program_)glDeleteProgram(program_);
 if(vbo_)glDeleteBuffers(1,&vbo_);
 if(vao_)glDeleteVertexArrays(1,&vao_);
 glDeleteTextures(3,planes_);
 program_=vao_=vbo_=0;for(auto& x:planes_)x=0;width_=height_=0;
 return ok();
}
}
