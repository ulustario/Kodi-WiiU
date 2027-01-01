// SPDX-License-Identifier: GPL-2.0-or-later
// Bootstrap diagnostico separato: lo stesso menu/renderer Kodi, solo fixture SD nota.
#include "app_settings.hpp"
#include "display.hpp"
#include "screen.hpp"
#include "local_file_playback.h"
#include "packet_bounds_vectors.h"
#include "video_presenter.h"
#include "pixel_oracle.h"
#include "shader_platform.hpp"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <gl/gl.h>
#include <gx2gl/present.h>
#include <gx2gl/shader_cache.h>
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <whb/sdcard.h>
#include <proc_ui/procui.h>
#include <array>
#include <chrono>
#include <thread>
#include <vector>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <string>
extern "C" {
#include <libavutil/error.h>
#include <libavutil/pixfmt.h>
}
namespace {
using kodi_local_app::AppSettings;
using kodi_local_app::Display;
using kodi_gui_image_local::Screen;
using kodi_gui_image_local::Request;
using kodi_video_present::VideoPresenter;
using kodi_local_file_playback::FileStatus;
using kodi_local_playback::DecodedFrameView;
using kodi_local_playback::PresentDecision;
using kodi_local_playback::PixelFormat;
using Clock=std::chrono::steady_clock;
constexpr char fixturePath[]="fs:/vol/content/xbt-fixtures";
// Il launcher controllato ha solo il set sintetico immutabile nella radice SD.
constexpr char relativePath[]="sample.mp4";
constexpr char canonicalMount[]="/vol/external01";
constexpr unsigned fixtureBytes=10061;
constexpr std::uint32_t fixtureCrc=UINT32_C(0xd764e49b);
constexpr std::uint32_t frameCrc[8][3]={
 {0x2f363f3a,0x3d5fa1e3,0x22439648},{0x102573f0,0xd316c2e2,0xb144c407},
 {0xfb49a407,0x62e49376,0x362b0468},{0x4928363f,0x8fd948ca,0xa74cff5f},
 {0xbfa067d9,0x174a3cb5,0x066219e4},{0x84612307,0x76e5c85b,0x68aec7e2},
 {0x8b721252,0xe7d1e699,0xdc83a9bf},{0xdb0b7f3d,0x2ab1dd0e,0x790bfd51},
};
bool Running(){return WHBProcIsRunning()&&ProcUIInForeground();}
std::uint32_t CrcUpdate(std::uint32_t crc,const std::uint8_t* bytes,size_t count){
 for(size_t i=0;i<count;++i){crc^=bytes[i];for(unsigned b=0;b<8;++b)crc=(crc>>1)^((crc&1)?UINT32_C(0xedb88320):0);}
 return crc;
}
#if defined(KODI_SD_APP_SELFTEST) && defined(KODI_LOCAL_APP_PADDED_SELFTEST)
bool VerifyPadding(const char* stage,unsigned frame){
 constexpr unsigned w=Display::StorageWidth-Display::Width,h=Display::Height;
 static_assert(w==42&&h==480);
 std::vector<std::uint8_t> raw(size_t(w)*h*4);
 glReadPixels(Display::Width,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,raw.data());
 constexpr int expected[]={26,51,77,102};
 unsigned error=0;
 for(size_t i=0;i<raw.size();++i)error=std::max(error,unsigned(std::abs(int(raw[i])-expected[i%4])));
 const auto err=glGetError();
 OSReport("KODI_SD_APP_PADDING stage=%s frame=%u logical=854x480 padding=42x480 pixels=%u max_error=%u gl=%x\n",
          stage,frame,w*h,error,unsigned(err));
 return err==GL_NO_ERROR&&error<=1;
}
#endif
class Application {
 AppSettings settings;
 Display display;
 Screen screen;
 VideoPresenter video;
 bool settingsLive=false,displayLive=false,screenLive=false,videoLive=false;
 bool sdMounted=false,testStop=false,requestedStop=false;
 unsigned presented=0;
 std::string fullPath;
 Clock::time_point firstFrame{},started=Clock::now();
#if defined(KODI_SD_APP_SELFTEST)
 std::int64_t syntheticEpoch=0;
#endif
 unsigned Time()const{
  return static_cast<unsigned>(std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now()-started).count())+1000;
 }
 bool Menu(){
  if(!screen.Process(Time())||!screen.Render())return false;
#if defined(KODI_SD_APP_SELFTEST)
  constexpr int xs[]={90,213,336,90,213,336},ys[]={150,150,150,330,330,330};
  constexpr unsigned char expected[][4]={{200,20,90,255},{50,210,110,255},{30,180,210,255},
    {31,13,7,255},{96,160,224,255},{220,90,30,255}};
  unsigned maxError=0;
  glBindFramebuffer(GL_FRAMEBUFFER,display.Framebuffer());
  for(unsigned i=0;i<6;++i){
   std::array<unsigned char,4> got{};
   glReadPixels(xs[i],ys[i],1,1,GL_RGBA,GL_UNSIGNED_BYTE,got.data());
   for(unsigned c=0;c<4;++c)maxError=std::max(maxError,unsigned(std::abs(int(got[c])-int(expected[i][c]))));
  }
  const auto err=glGetError();
  if(err!=GL_NO_ERROR||maxError>3){
   OSReport("KODI_SD_APP_MENU_PIXELS_FAIL max_error=%u gl=%x\n",maxError,unsigned(err));return false;}
  OSReport("KODI_SD_APP_MENU_PIXELS samples=6 max_error=%u focus=%u\n",maxError,unsigned(screen.Focused()));
#if defined(KODI_LOCAL_APP_PADDED_SELFTEST)
  if(!VerifyPadding("menu",0))return false;
#endif
#endif
  return display.Present();
 }
 bool Mount(){
  if(sdMounted)return false; // ownership esplicita, mai dedotta dal buffer statico WHB
  if(!WHBMountSdCard())return false;
  sdMounted=true;
  const char* mount=WHBGetSdCardMountPath();
  if(!mount||std::strcmp(mount,canonicalMount))return false;
  fullPath=std::string("fs:")+canonicalMount+"/"+relativePath;
  OSReport("KODI_SD_APP_MOUNT actual_whb=1 owned=1\n");
  return true;
 }
 bool VerifyFixture(){
  if(!sdMounted||fullPath.empty())return false;
  auto* file=std::fopen(fullPath.c_str(),"rb");if(!file)return false;
  std::array<std::uint8_t,4096> chunk{};
  std::uint32_t crc=UINT32_C(0xffffffff);
  size_t total=0;bool complete=false;
  for(unsigned reads=0;reads<5;++reads){
   const auto got=std::fread(chunk.data(),1,chunk.size(),file);
   if(got>fixtureBytes-total)break;
   crc=CrcUpdate(crc,chunk.data(),got);total+=got;
   if(got<chunk.size()){complete=std::feof(file)&&!std::ferror(file);break;}
  }
  const bool closed=std::fclose(file)==0;
  if(!complete||!closed||total!=fixtureBytes||(crc^UINT32_C(0xffffffff))!=fixtureCrc){
   OSReport("KODI_SD_APP_FIXTURE_FAIL bytes=%u crc=%08x closed=%u\n",unsigned(total),
    unsigned(crc^UINT32_C(0xffffffff)),unsigned(closed));return false;}
  OSReport("KODI_SD_APP_FIXTURE bytes=10061 crc=d764e49b actual_stdio=1 closed=1\n");
  return true;
 }
 bool Unmount(){
  if(!sdMounted)return true;
  if(!WHBUnmountSdCard()){OSReport("KODI_SD_APP_UNMOUNT_FAIL\n");return false;}
  sdMounted=false; // non usare WHBGetSdCardMountPath dopo unmount: può essere stale
  bool absent=false;
  if(!fullPath.empty()){
   auto* file=std::fopen(fullPath.c_str(),"rb");absent=file==nullptr;
   if(file)(void)std::fclose(file);
  }
  fullPath.clear();
  if(!absent){OSReport("KODI_SD_APP_UNMOUNT_OPEN_FAIL\n");return false;}
  OSReport("KODI_SD_APP_UNMOUNT actual_whb=1 reopen_blocked=1 owned=0\n");
  return true;
 }
 static PresentDecision Receive(void* self,const DecodedFrameView& frame){
  return static_cast<Application*>(self)->Frame(frame);
 }
 PresentDecision Frame(const DecodedFrameView& frame){
  if(!Running()){requestedStop=true;return PresentDecision::Stop;}
  if(frame.index!=presented||frame.index>=8||frame.width!=96||frame.height!=48||
     frame.pts_us!=int64_t(frame.index)*40000||frame.duration_us!=40000||
     frame.format!=PixelFormat::YUV420P||frame.source_color_space!=AVCOL_SPC_BT470BG||frame.full_range||
     !frame.plane[0]||!frame.plane[1]||!frame.plane[2]||frame.stride[0]<96||frame.stride[1]<48||frame.stride[2]<48)
   return PresentDecision::Failed;
  for(unsigned i=0;i<3;++i)if(frame.crc[i]!=frameCrc[frame.index][i])return PresentDecision::Failed;
#if defined(KODI_SD_APP_SELFTEST)
  if(testStop&&frame.index==2){
   if(!screen.InjectSyntheticTouch(true,640,240,syntheticEpoch+5000000000LL)||
      !screen.InjectSyntheticTouch(false,0,0,syntheticEpoch+5100000000LL))return PresentDecision::Failed;
  }
#else
  if(!screen.Poll())return PresentDecision::Failed;
#endif
  if(screen.Consume()==Request::Back){requestedStop=true;return PresentDecision::Stop;}
  if(!frame.index)firstFrame=Clock::now();
  const auto due=firstFrame+std::chrono::microseconds(frame.pts_us);
  while(Clock::now()<due){
   if(!Running()){requestedStop=true;return PresentDecision::Stop;}
   std::this_thread::sleep_for(std::chrono::milliseconds(1));
  }
  if(!video.Present(frame,display.Framebuffer(),Display::Width,Display::Height)){
   OSReport("KODI_SD_APP_VIDEO_RENDER_FAIL index=%u\n",frame.index);return PresentDecision::Failed;}
#if defined(KODI_SD_APP_SELFTEST)
  std::vector<std::uint8_t> rgba(size_t(Display::Width)*Display::Height*4);
  glBindFramebuffer(GL_FRAMEBUFFER,display.Framebuffer());
  glReadPixels(0,0,Display::Width,Display::Height,GL_RGBA,GL_UNSIGNED_BYTE,rgba.data());
  const unsigned error=kodi_video_present::PixelError(frame,rgba.data(),Display::Width,Display::Height);
  const auto err=glGetError();
  if(err!=GL_NO_ERROR||error>3){
   OSReport("KODI_SD_APP_VIDEO_PIXELS_FAIL index=%u max_error=%u gl=%x\n",frame.index,error,unsigned(err));return PresentDecision::Failed;}
  OSReport("KODI_SD_APP_VIDEO_PIXELS index=%u pixels=%u max_error=%u\n",frame.index,unsigned(Display::Width*Display::Height),error);
#if defined(KODI_LOCAL_APP_PADDED_SELFTEST)
  if(!VerifyPadding("video",frame.index))return PresentDecision::Failed;
#endif
#endif
  if(!display.Present())return PresentDecision::Failed;
  ++presented;
  OSReport("KODI_SD_APP_FRAME index=%u pts_us=%d crc=%08x,%08x,%08x mirrored=1\n",
   frame.index,int(frame.pts_us),frame.crc[0],frame.crc[1],frame.crc[2]);
  return PresentDecision::Continue;
 }
 bool Play(bool stop=false){
  if(!settings.PlaybackEnabled())return false;
  testStop=stop;requestedStop=false;presented=0;
  if(!Mount()||!VerifyFixture()){(void)Unmount();return false;}
  const auto r=kodi_local_file_playback::PlayMountedSdFile(relativePath,Receive,this);
  const bool complete=r.status==FileStatus::Complete&&!requestedStop&&presented==8&&r.decoded==8&&r.reused==6&&r.ffmpeg_rc==0;
  const bool cancelled=r.status==FileStatus::Stopped&&requestedStop&&presented<8&&r.decoded==presented+1&&
   r.reused==(r.decoded>=2?r.decoded-2:0)&&r.ffmpeg_rc==AVERROR_EXIT;
  bool ok=(complete||cancelled)&&r.presented==presented&&r.file_opened&&r.file_closed&&r.file_bytes==fixtureBytes&&
   r.read_calls>0&&r.seek_calls>=2&&r.size_queries>0&&r.bytes_read>0&&r.held_after_decoder_close&&r.pool_released;
#if defined(KODI_SD_APP_SELFTEST)
  ok=ok&&(stop?(cancelled&&presented==2&&r.decoded==3&&r.reused==1):complete);
#endif
  OSReport("KODI_SD_APP_PLAYBACK_%s status=%s decoded=%u presented=%u reused=%u retained=%u pool_released=%u file_closed=%u\n",
   ok?"PASS":"FAIL",complete?"complete":cancelled?"stopped":"error",r.decoded,r.presented,r.reused,
   unsigned(r.held_after_decoder_close),unsigned(r.pool_released),unsigned(r.file_closed));
  // Il decoder ha già chiuso il file e tutte le reference prima di rimuovere il mount.
  const bool unmounted=Unmount();
  if(!ok||!unmounted)return false;
  if(complete){
   const auto end=firstFrame+std::chrono::microseconds(320000);
   while(Clock::now()<end&&Running())std::this_thread::sleep_for(std::chrono::milliseconds(1));
  }
  if(!Running())return true;
  if(!Menu())return false;
  OSReport("KODI_SD_APP_MENU_RESTORED original=1\n");
  return true;
 }
#if defined(KODI_SD_APP_SELFTEST)
 bool TapPlay(int64_t at){
  if(!screen.InjectSyntheticTouch(true,200,240,at)||!screen.InjectSyntheticTouch(false,0,0,at+100000000LL)||
     screen.Consume()!=Request::PlayLocal||screen.Consume()!=Request::None)return false;
  OSReport("KODI_SD_APP_TOUCH play=1 real_route=1 synthetic=1\n");return true;
 }
#endif
public:
 bool Start(){
  const auto bounds=kodi_local_file_playback::packet_bounds_test::Run();
  if(!bounds.ok||bounds.checks!=101066)return false;
  OSReport("KODI_SD_APP_BOUNDS checks=101066 actual=1\n");
  settingsLive=settings.Start();
  if(!settingsLive||!settings.PlaybackEnabled()||settings.AutoPlay())return false;
  OSReport("KODI_SD_APP_SETTINGS original=1 loaded=1 autoplay=0 writes=0\n");
  displayLive=display.Start();if(!displayLive)return false;
  screenLive=screen.Init(display.Framebuffer(),Display::Width,Display::Height,fixturePath);if(!screenLive)return false;
  videoLive=video.Init();if(!videoLive)return false;
  if(!Menu())return false;
  OSReport("KODI_SD_APP_MENU original=1 menu_presents=1 fbo=854x480\n");
  return true;
 }
 bool Run(){
#if defined(KODI_SD_APP_SELFTEST)
  if(!Running()||!screen.Poll()||screen.Consume()!=Request::None)return false;
  OSReport("KODI_SD_APP_VPAD real_poll=1 physical_unverified=1\n");
  syntheticEpoch=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch()).count();
  if(syntheticEpoch<0||syntheticEpoch>std::numeric_limits<int64_t>::max()-8000000000LL||
     !screen.InjectSyntheticTouch(false,0,0,syntheticEpoch)||screen.Consume()!=Request::None)return false;
  if(!TapPlay(syntheticEpoch+1000000000LL)||!Play()||!Running()||!TapPlay(syntheticEpoch+3000000000LL)||!Play(true)||!Running())return false;
  if(!screen.InjectSyntheticTouch(true,640,240,syntheticEpoch+7000000000LL)||!screen.InjectSyntheticTouch(false,0,0,syntheticEpoch+7100000000LL)||
     screen.Consume()!=Request::Back||screen.Consume()!=Request::None)return false;
  OSReport("KODI_SD_APP_TOUCH back=1 real_route=1 synthetic=1\n");return true;
#else
  while(Running()){
   if(!screen.Poll())return false;
   const auto request=screen.Consume();
   if(request==Request::Back)return true;
   if(request==Request::PlayLocal){if(!Play())return false;}
   else if(!Menu())return false;
  }
  return true;
#endif
 }
 bool Stop(){
  const bool allLive=videoLive&&screenLive&&displayLive&&settingsLive;
  bool ok=Unmount();
  if(videoLive){const bool released=video.Shutdown();ok=ok&&released;videoLive=false;}
  if(screenLive){const bool released=screen.Shutdown();ok=ok&&released;screenLive=false;}
  if(displayLive){const bool released=display.Stop();ok=ok&&released;displayLive=false;}
  if(settingsLive){const bool released=settings.Stop();ok=ok&&released;settingsLive=false;}
  OSReport("KODI_SD_APP_TEARDOWN_%s all_started=%u released=1\n",ok?"PASS":"FAIL",unsigned(allLive));
  return ok;
 }
};
}
int main(){
 static_assert(sizeof(void*)==4&&__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big endian");
 WHBProcInit();
 auto context=GX2GL_CreateContext();
 if(!context||GX2GL_MakeCurrent(context)!=0){
  if(context)GX2GL_DeleteContext(context);
  WHBProcShutdown();OSReport("KODI_SD_APP_FAIL context\n");return 1;
 }
 GX2GL_SetShaderCacheDirectory(nullptr);
 kodi_shader_platform::InitFileSystem();CServiceBroker::CreateLogging();
 bool ok=false;
 {
  Application app;if(app.Start())ok=app.Run();
  const bool clean=app.Stop();ok=ok&&clean;
 }
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 kodi_shader_platform::ShutdownFileSystem();GX2GL_DeleteContext(context);WHBProcShutdown();
 OSReport("KODI_SD_APP_%s rc=%u (fixed synthetic SD, no general media, network or physical verification)\n",ok?"PASS":"FAIL",ok?0u:1u);
 return ok?0:1;
}
