// SPDX-License-Identifier: GPL-2.0-or-later
// Sonda separata, non modifica il launcher: shadow uniform, heap, readback.
#include <gl/gl.h>
#include <gx2gl/present.h>
#include <gx2gl/shader_cache.h>
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <proc_ui/procui.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <malloc.h>
#include <vector>
#include "original_video_shaders.hpp"
namespace {
constexpr unsigned width=854,height=480,storageWidth=896;
constexpr unsigned guard=64;
using Matrix=std::array<float,16>;
Matrix matrix(unsigned seq,unsigned which){
 Matrix x{};
 x[0]=1.f+float(seq+which)/64.f;x[5]=1.f;x[10]=1.f;x[15]=1.f;
 x[12]=float(seq)/32.f;x[13]=float(which)/16.f;
 return x;
}
bool ok(){return glGetError()==GL_NO_ERROR;}
GLuint shader(GLenum type,const char* text){
 GLuint s=glCreateShader(type);
 if(!s)return 0;
 glShaderSource(s,1,&text,nullptr);glCompileShader(s);
 GLint compiled=0;glGetShaderiv(s,GL_COMPILE_STATUS,&compiled);
 if(!compiled||!ok()){glDeleteShader(s);return 0;}
 return s;
}
struct Program {
 GLuint id=0;
 std::array<GLint,3> loc{};
 std::array<Matrix,3> expected{};
 bool initialized=false;
 bool Init(){
  GLuint vs=shader(GL_VERTEX_SHADER,vertex),fs=shader(GL_FRAGMENT_SHADER,fragment);
  if(!vs||!fs){if(vs)glDeleteShader(vs);if(fs)glDeleteShader(fs);return false;}
  id=glCreateProgram();glAttachShader(id,vs);glAttachShader(id,fs);glLinkProgram(id);
  GLint linked=0;glGetProgramiv(id,GL_LINK_STATUS,&linked);
  glDetachShader(id,vs);glDetachShader(id,fs);glDeleteShader(vs);glDeleteShader(fs);
  if(!linked||!ok())return false;
  const char* names[]={"m_yuvmat","m_proj","m_model"};
  for(unsigned i=0;i<3;i++){loc[i]=glGetUniformLocation(id,names[i]);if(loc[i]<0)return false;}
  return loc[0]!=loc[1]&&loc[0]!=loc[2]&&loc[1]!=loc[2]&&ok();
 }
 bool Check(const char* stage,unsigned seq)const{
  if(!initialized)return true;
  for(unsigned i=0;i<3;i++){
   Matrix got{};
   OSReport("KODI_UNIFORM_STRESS_GET stage=%s seq=%u program=%u which=%u loc=%d\n",stage,seq,id,i,loc[i]);
   glGetUniformfv(id,loc[i],got.data());
   if(!ok()||std::memcmp(got.data(),expected[i].data(),sizeof(Matrix))!=0){
    OSReport("KODI_UNIFORM_STRESS_SHADOW_FAIL stage=%s seq=%u program=%u which=%u\n",stage,seq,id,i);return false;
   }
  }
  return true;
 }
 bool Set(const char* stage,unsigned seq){
  glUseProgram(id);
  if(!ok())return false;
  for(unsigned i=0;i<3;i++){
   expected[i]=matrix(seq,i);
   OSReport("KODI_UNIFORM_STRESS_SET stage=%s seq=%u program=%u which=%u loc=%d words=16\n",stage,seq,id,i,loc[i]);
   glUniformMatrix4fv(loc[i],1,GL_FALSE,expected[i].data());
   if(!ok())return false;
  }
  initialized=true;
  const bool valid=Check("after-set",seq);
  glUseProgram(0);return valid&&ok();
 }
 bool Destroy(){
  glUseProgram(0);if(id)glDeleteProgram(id);
  bool valid=!id||!glIsProgram(id);id=0;initialized=false;return valid&&ok();
 }
};
bool heap(unsigned seq){
 // Stesse classi di taglia del readback app + descrittori shadow.
 constexpr size_t sizes[]={12,48,64,width*height*4,storageWidth*height*4};
 void* blocks[5]{};
 bool valid=true;
 for(unsigned i=0;i<5;i++){
  blocks[i]=(i>=3)?memalign(64,sizes[i]):std::malloc(sizes[i]);
  if(!blocks[i]){valid=false;break;}
  std::memset(blocks[i],int((seq+i)&255),sizes[i]);
 }
 for(unsigned i=0;i<5;i++)if(blocks[i]){
  auto* p=static_cast<uint8_t*>(blocks[i]);
  if(!std::all_of(p,p+sizes[i],[&](uint8_t v){return v==uint8_t(seq+i);}))valid=false;
 }
 // Liberazione in ordine alterno, non si leggono blocchi già liberati.
 for(unsigned i: {3u,1u,4u,0u,2u})std::free(blocks[i]);
 OSReport("KODI_UNIFORM_STRESS_HEAP seq=%u exact=%u\n",seq,unsigned(valid));return valid;
}
struct Surface {
 GLuint texture=0,fbo=0;
 bool Init(){
  glGenTextures(1,&texture);glBindTexture(GL_TEXTURE_2D,texture);
  glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
  glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,storageWidth,height,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
  glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,texture,0);
  return texture&&fbo&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE&&ok();
 }
 bool Read(unsigned seq){
  glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,width,height);
  glDisable(GL_SCISSOR_TEST);glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
  glClearColor(.125f,.5f,.875f,1.f);glClear(GL_COLOR_BUFFER_BIT);glFinish();
  constexpr unsigned bytes=width*height*4;
  std::vector<uint8_t> data(bytes+2*guard,0xa5);
  glPixelStorei(GL_PACK_ALIGNMENT,4);glPixelStorei(GL_PACK_ROW_LENGTH,0);
  glPixelStorei(GL_PACK_SKIP_ROWS,0);glPixelStorei(GL_PACK_SKIP_PIXELS,0);
  OSReport("KODI_UNIFORM_STRESS_READ_BEGIN seq=%u bytes=%u\n",seq,bytes);
  glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,data.data()+guard);
  const bool canary=std::all_of(data.begin(),data.begin()+guard,[](uint8_t x){return x==0xa5;})&&
   std::all_of(data.end()-guard,data.end(),[](uint8_t x){return x==0xa5;});
  constexpr int expected[]={32,128,223,255};
  unsigned error=0;
  for(unsigned i=0;i<bytes;i++)error=std::max(error,unsigned(std::abs(int(data[guard+i])-expected[i%4])));
  GLenum gl=glGetError();
  OSReport("KODI_UNIFORM_STRESS_READ_END seq=%u pixels=%u max_error=%u guards=%u gl=%x\n",seq,width*height,error,unsigned(canary),unsigned(gl));
  glBindFramebuffer(GL_FRAMEBUFFER,0);
  return canary&&error<=1&&gl==GL_NO_ERROR&&ok();
 }
 bool Destroy(){
  glBindFramebuffer(GL_FRAMEBUFFER,0);if(fbo)glDeleteFramebuffers(1,&fbo);if(texture)glDeleteTextures(1,&texture);
  const bool valid=(!fbo||!glIsFramebuffer(fbo))&&(!texture||!glIsTexture(texture));fbo=texture=0;return valid&&ok();
 }
};
bool run(){
 Program a,b;Surface f;
 bool valid=a.Init()&&b.Init()&&f.Init();
 // Fase 1: ripetute scritture vere, senza readback o churn.
 for(unsigned i=0;valid&&i<16;i++)valid=a.Check("before-repeat",i)&&a.Set("repeat",i);
 if(valid)OSReport("KODI_UNIFORM_STRESS_STAGE repeat=16 matrices=48 exact=1\n");
 // Fase 2: alterna i due programmi e churn nello stesso heap newlib.
 for(unsigned i=0;valid&&i<16;i++)
  valid=heap(i)&&a.Check("after-heap",i)&&b.Check("after-heap",i)&&a.Set("heap",i+16)&&b.Set("heap",i+32);
 if(valid)OSReport("KODI_UNIFORM_STRESS_STAGE heap=16 matrices=96 exact=1\n");
 // Fase 3: readback reale completo e canary, ripetizione dopo present.
 for(unsigned i=0;valid&&i<8;i++){
  valid=f.Read(i)&&a.Check("after-read",i)&&b.Check("after-read",i);
  if(valid){glBindFramebuffer(GL_FRAMEBUFFER,0);glClearColor(0,0,0,1);glClear(GL_COLOR_BUFFER_BIT);glFinish();
   valid=ok()&&WHBProcIsRunning()&&ProcUIInForeground()&&GX2GL_Present()==0;}
  if(valid)valid=a.Check("after-present",i)&&b.Check("after-present",i)&&a.Set("read",i+48)&&b.Set("read",i+56);
 }
 if(valid)OSReport("KODI_UNIFORM_STRESS_STAGE read=8 matrices=48 pixels=3279360 guards=1 exact=1\n");
 const bool c=f.Destroy(),d=b.Destroy(),e=a.Destroy();
 OSReport("KODI_UNIFORM_STRESS_CLEANUP framebuffer=%u program_b=%u program_a=%u\n",unsigned(c),unsigned(d),unsigned(e));
 return valid&&c&&d&&e;
}
}
int main(){
 static_assert(sizeof(void*)==4&&__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big endian");
 WHBProcInit();
 auto context=GX2GL_CreateContext();
 bool valid=context&&GX2GL_MakeCurrent(context)==0;
 if(valid){GX2GL_SetShaderCacheDirectory(nullptr);valid=run();}
 if(context)GX2GL_DeleteContext(context);
 WHBProcShutdown();
 OSReport("KODI_UNIFORM_STRESS_%s rc=%u\n",valid?"PASS":"FAIL",unsigned(!valid));
 return valid?0:1;
}
