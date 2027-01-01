// SPDX-License-Identifier: GPL-2.0-or-later
#define GL_GLEXT_PROTOTYPES 1
#include <GL/glcorearb.h>
#include <EGL/egl.h>
#include <cstdio>
#include <fstream>
#include <vector>
#include "video_presenter.h"
#include "pixel_oracle.h"
#include "fixture_h264.h"
using namespace kodi_local_playback;
using namespace kodi_video_present;
static uint32_t crc(const uint8_t* p,unsigned n){uint32_t x=0xffffffff;while(n--){x^=*p++;for(int i=0;i<8;i++)x=(x>>1)^((x&1)?0xedb88320:0);}return ~x;}
int main(int argc,char** argv){
 if(argc!=2)return 2;
 EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint a,b;if(!eglInitialize(d,&a,&b)||!eglBindAPI(EGL_OPENGL_API))return 3;
 const EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
 EGLConfig cfg;EGLint n;if(!eglChooseConfig(d,attr,&cfg,1,&n)||n!=1)return 4;
 const EGLint pbuf[]={EGL_WIDTH,96,EGL_HEIGHT,48,EGL_NONE}; auto s=eglCreatePbufferSurface(d,cfg,pbuf);auto c=eglCreateContext(d,cfg,EGL_NO_CONTEXT,nullptr);
 if(!eglMakeCurrent(d,s,s,c))return 5;
 std::printf("KODI_VIDEO_HOST_GL %s / %s\n",glGetString(GL_VERSION),glGetString(GL_RENDERER));
 GLuint tex,fbo;glGenTextures(1,&tex);glBindTexture(GL_TEXTURE_2D,tex);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,96,48,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
 VideoPresenter presenter;if(!presenter.Init())return 6;
 std::ifstream in(argv[1],std::ios::binary);constexpr int W=96,H=48;std::vector<uint8_t> raw(W*H*3/2),pixels(W*H*4);unsigned worst=0;
 // Host usa il bitstream realmente decodificato da FFmpeg CLI e coefficienti BT601
 // indipendenti; il target ripeterebbe con PlayFixture e CConvertMatrix originali.
 for(unsigned i=0;i<8;i++){
  if(!in.read(reinterpret_cast<char*>(raw.data()),raw.size()))return 7;
  DecodedFrameView f{};f.width=W;f.height=H;f.format=PixelFormat::YUV420P;f.index=i;f.pts_us=i*40000;f.duration_us=40000;f.source_color_space=5;
  const int offsets[]={0,W*H,W*H+W*H/4};std::vector<uint8_t> padded[3];
  for(int j=0;j<3;j++){int w=j?W/2:W,h=j?H/2:H;f.crc[j]=crc(raw.data()+offsets[j],w*h);if(f.crc[j]!=fixture_crc[i][j])return 8;f.stride[j]=w+17;padded[j].resize(f.stride[j]*h,0xcd);for(int y=0;y<h;y++)std::copy_n(raw.data()+offsets[j]+y*w,w,padded[j].data()+y*f.stride[j]);f.plane[j]=padded[j].data();}
  constexpr float y=255.f/219.f,cb=255.f/224.f,kr=.299f,kb=.114f,kg=1-kr-kb;
  const float m[16]={y,y,y,0,0,-2*kb*(1-kb)/kg*cb,2*(1-kb)*cb,0,2*(1-kr)*cb,-2*kr*(1-kr)/kg*cb,0,0,
  -16.f/219.f-2*(1-kr)*128.f/224.f,-16.f/219.f+2*(kb*(1-kb)+kr*(1-kr))/kg*128.f/224.f,-16.f/219.f-2*(1-kb)*128.f/224.f,1};std::copy_n(m,16,f.yuv_to_rgb);
  if(!presenter.Present(f,fbo,W,H))return 9;
  glBindFramebuffer(GL_FRAMEBUFFER,fbo);glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());if(glGetError())return 10;
  unsigned err=PixelError(f,pixels.data(),W,H);worst=std::max(worst,err);std::printf("KODI_VIDEO_HOST_FRAME %u pts=%lld max_error=%u crc=%08x\n",i,(long long)f.pts_us,err,crc(pixels.data(),pixels.size()));if(err>3)return 11;
  f.stride[0]=W-1;if(presenter.Present(f,fbo,W,H))return 12;
 }
 if(in.peek()!=EOF||!presenter.Shutdown())return 13;
 glDeleteTextures(1,&tex);glDeleteFramebuffers(1,&fbo);eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,c);eglDestroySurface(d,s);eglTerminate(d);
 std::printf("KODI_VIDEO_HOST_PASS frames=8 pixels=36864 max_error=%u\n",worst);return 0;
}
