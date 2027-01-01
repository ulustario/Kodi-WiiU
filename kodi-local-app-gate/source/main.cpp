// SPDX-License-Identifier: GPL-2.0-or-later
// Bootstrap diagnostico locale: UI Kodi originale, decoder software e renderer reale.
#include "app_settings.hpp"
#include "display.hpp"
#include "screen.hpp"
#include "local_playback.h"
#include "video_presenter.h"
#include "shader_platform.hpp"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <gl/gl.h>
#include <gx2gl/present.h>
#include <gx2gl/shader_cache.h>
#include <coreinit/debug.h>
#include <coreinit/time.h>
#include <coreinit/thread.h>
#include <whb/proc.h>
#include <proc_ui/procui.h>
#include <cstdint>
#include <chrono>
#include <thread>
#include <array>
#include <vector>
#include <cstdlib>
#include <limits>
#include "pixel_oracle.h"
namespace {
using kodi_local_app::AppSettings;
using kodi_local_app::Display;
using kodi_gui_image_local::Screen;
using kodi_gui_image_local::Request;
using kodi_video_present::VideoPresenter;
using namespace kodi_local_playback;
constexpr char fixturePath[]="fs:/vol/content/xbt-fixtures";
using Clock=std::chrono::steady_clock;
bool Running(){return WHBProcIsRunning()&&ProcUIInForeground();}
class Application {
public:
 AppSettings settings;
 Display display;
 Screen screen;
 VideoPresenter video;
 bool settingsLive=false,displayLive=false,screenLive=false,videoLive=false;
 bool testStop=false,requestedStop=false;
 unsigned presented=0;
#if defined(KODI_LOCAL_APP_SELFTEST)
 int64_t syntheticEpoch=0;
#endif
 Clock::time_point firstFrame{},started=Clock::now();
 unsigned Time()const{
  return static_cast<unsigned>(std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now()-started).count())+1000;
 }
 bool Menu(){
  if(!screen.Process(Time())||!screen.Render())return false;
#if defined(KODI_LOCAL_APP_SELFTEST)
  constexpr int xs[]={90,213,336,90,213,336};
  constexpr int ys[]={150,150,150,330,330,330};
  constexpr unsigned char expected[][4]={{200,20,90,255},{50,210,110,255},{30,180,210,255},
    {31,13,7,255},{96,160,224,255},{220,90,30,255}};
  unsigned maxError=0;
  glBindFramebuffer(GL_FRAMEBUFFER,display.Framebuffer());
  for(unsigned i=0;i<6;++i){
   std::array<unsigned char,4> got{};
   glReadPixels(xs[i],ys[i],1,1,GL_RGBA,GL_UNSIGNED_BYTE,got.data());
   for(unsigned c=0;c<4;++c)maxError=std::max(maxError,unsigned(std::abs(int(got[c])-int(expected[i][c]))));
  }
  const GLenum uiError=glGetError();
  if(uiError!=GL_NO_ERROR||maxError>3){OSReport("KODI_LOCAL_APP_MENU_PIXELS_FAIL max_error=%u gl=%x\n",maxError,unsigned(uiError));return false;}
  OSReport("KODI_LOCAL_APP_MENU_PIXELS samples=6 max_error=%u focus=%u\n",maxError,unsigned(screen.Focused()));
#endif
  return display.Present();
 }
 bool Start(){
  settingsLive=settings.Start();
  if(!settingsLive||!settings.PlaybackEnabled()||settings.AutoPlay())return false;
  OSReport("KODI_LOCAL_APP_SETTINGS original=1 loaded=1 autoplay=0 writes=0\n");
  displayLive=display.Start();
  if(!displayLive)return false;
  screenLive=screen.Init(display.Framebuffer(),Display::Width,Display::Height,fixturePath);
  if(!screenLive)return false;
  videoLive=video.Init();
  if(!videoLive)return false;
  if(!Menu())return false;
  OSReport("KODI_LOCAL_APP_MENU original=1 menu_presents=1 fbo=854x480\n");
  return true;
 }
 static PresentDecision Receive(void* self,const DecodedFrameView& frame){
  return static_cast<Application*>(self)->Frame(frame);
 }
 PresentDecision Frame(const DecodedFrameView& frame){
  if(!Running()){requestedStop=true;return PresentDecision::Stop;}
  if(frame.index!=presented||frame.pts_us!=int64_t(frame.index)*40000||frame.duration_us!=40000||
     frame.format!=PixelFormat::YUV420P||!frame.plane[0]||!frame.plane[1]||!frame.plane[2])return PresentDecision::Failed;
#if defined(KODI_LOCAL_APP_SELFTEST)
  if(testStop&&frame.index==2){
   // La stessa route autentica touch: nessun comando impostato direttamente.
   if(!screen.InjectSyntheticTouch(true,640,240,syntheticEpoch+5000000000LL)||
      !screen.InjectSyntheticTouch(false,0,0,syntheticEpoch+5100000000LL))return PresentDecision::Failed;
  }
#else
  if(!screen.Poll())return PresentDecision::Failed;
#endif
  auto request=screen.Consume();
  if(request==Request::Back){requestedStop=true;return PresentDecision::Stop;}
  if(!frame.index)firstFrame=Clock::now();
  const auto due=firstFrame+std::chrono::microseconds(frame.pts_us);
  while(Clock::now()<due){
   if(!Running()){requestedStop=true;return PresentDecision::Stop;}
   std::this_thread::sleep_for(std::chrono::milliseconds(1));
  }
  if(!video.Present(frame,display.Framebuffer(),Display::Width,Display::Height)){
   OSReport("KODI_LOCAL_APP_VIDEO_RENDER_FAIL index=%u\n",frame.index);return PresentDecision::Failed;}
#if defined(KODI_LOCAL_APP_SELFTEST)
  // Lettura reale completa prima del mirror; oracolo BT.601/709 indipendente dal GLSL.
  std::vector<uint8_t> rgba(size_t(Display::Width)*Display::Height*4);
  glBindFramebuffer(GL_FRAMEBUFFER,display.Framebuffer());
  glReadPixels(0,0,Display::Width,Display::Height,GL_RGBA,GL_UNSIGNED_BYTE,rgba.data());
  const unsigned error=kodi_video_present::PixelError(frame,rgba.data(),Display::Width,Display::Height);
  const GLenum videoError=glGetError();
  if(videoError!=GL_NO_ERROR||error>3){
   OSReport("KODI_LOCAL_APP_VIDEO_PIXELS_FAIL index=%u max_error=%u gl=%x\n",frame.index,error,unsigned(videoError));return PresentDecision::Failed;}
  OSReport("KODI_LOCAL_APP_VIDEO_PIXELS index=%u pixels=%u max_error=%u\n",frame.index,unsigned(Display::Width*Display::Height),error);
#endif
  if(!display.Present())return PresentDecision::Failed;
  ++presented;
  OSReport("KODI_LOCAL_APP_FRAME index=%u pts_us=%d crc=%08x,%08x,%08x mirrored=1\n",
    frame.index,static_cast<int>(frame.pts_us),frame.crc[0],frame.crc[1],frame.crc[2]);
  return PresentDecision::Continue;
 }
 bool Play(bool stop=false){
  if(!settings.PlaybackEnabled())return false;
  testStop=stop;requestedStop=false;presented=0;
  auto result=PlayFixture(Receive,this);
  const bool complete=result.status==PlaybackStatus::Complete&&!requestedStop&&presented==8;
  const bool cancelled=result.status==PlaybackStatus::Stopped&&requestedStop&&presented<8;
  bool ok=(complete||cancelled)&&result.presented==presented&&result.decoded==8&&result.reused==6&&
   result.ffmpeg_rc==0&&result.held_after_decoder_close&&result.pool_released;
#if defined(KODI_LOCAL_APP_SELFTEST)
  ok=ok&&(stop?(cancelled&&presented==2):complete);
#endif
  OSReport("KODI_LOCAL_APP_PLAYBACK_%s status=%s decoded=%u presented=%u reused=%u retained=%u pool_released=%u\n",
    ok?"PASS":"FAIL",complete?"complete":cancelled?"stopped":"error",result.decoded,result.presented,result.reused,
    unsigned(result.held_after_decoder_close),unsigned(result.pool_released));
  if(!ok)return false;
  if(complete){
   // Mantieni l'ultimo frame fino alla sua fine logica (PTS280ms + 40ms).
   const auto end=firstFrame+std::chrono::microseconds(320000);
   while(Clock::now()<end&&Running())std::this_thread::sleep_for(std::chrono::milliseconds(1));
  }
  if(!Running())return true; // terminazione esterna; nessun ulteriore draw
  if(!Menu())return false;
  OSReport("KODI_LOCAL_APP_MENU_RESTORED original=1\n");
  return true;
 }
#if defined(KODI_LOCAL_APP_SELFTEST)
 bool TapPlay(int64_t at){
  if(!screen.InjectSyntheticTouch(true,200,240,at)||!screen.InjectSyntheticTouch(false,0,0,at+100000000LL)||
     screen.Consume()!=Request::PlayLocal||screen.Consume()!=Request::None)return false;
  OSReport("KODI_LOCAL_APP_TOUCH play=1 real_route=1 synthetic=1\n");
  return true;
 }
 bool Run(){
  if(!Running()||!screen.Poll()||screen.Consume()!=Request::None)return false;
  OSReport("KODI_LOCAL_APP_VPAD real_poll=1 physical_unverified=1\n");
  // Stesso clock monotono usato dal vero Poll; la Bridge rifiuta input
  // anteriori a lastTime e richiede un rilascio dopo un disconnect.
  syntheticEpoch=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch()).count();
  if(syntheticEpoch<0||syntheticEpoch>std::numeric_limits<int64_t>::max()-8000000000LL||
     !screen.InjectSyntheticTouch(false,0,0,syntheticEpoch)||screen.Consume()!=Request::None)return false;
  if(!TapPlay(syntheticEpoch+1000000000LL)||!Play()||!Running()||!TapPlay(syntheticEpoch+3000000000LL)||!Play(true)||!Running())return false;
  if(!screen.InjectSyntheticTouch(true,640,240,syntheticEpoch+7000000000LL)||!screen.InjectSyntheticTouch(false,0,0,syntheticEpoch+7100000000LL)||
     screen.Consume()!=Request::Back||screen.Consume()!=Request::None)return false;
  OSReport("KODI_LOCAL_APP_TOUCH back=1 real_route=1 synthetic=1\n");return true;
 }
#else
 bool Run(){
  while(Running()){
   if(!screen.Poll())return false;
   auto r=screen.Consume();
   if(r==Request::Back)return true;
   if(r==Request::PlayLocal){if(!Play())return false;}
   else if(!Menu())return false;
  }
  return true;
 }
#endif
 bool Stop(){
  const bool allLive=videoLive&&screenLive&&displayLive&&settingsLive;
  bool ok=true;
  if(videoLive){const bool released=video.Shutdown();ok=ok&&released;videoLive=false;}
  if(screenLive){const bool released=screen.Shutdown();ok=ok&&released;screenLive=false;}
  if(displayLive){const bool released=display.Stop();ok=ok&&released;displayLive=false;}
  if(settingsLive){const bool released=settings.Stop();ok=ok&&released;settingsLive=false;}
  OSReport("KODI_LOCAL_APP_TEARDOWN_%s all_started=%u released=1\n",ok?"PASS":"FAIL",unsigned(allLive));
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
  WHBProcShutdown();OSReport("KODI_LOCAL_APP_FAIL context\n");return 1;
 }
 GX2GL_SetShaderCacheDirectory(nullptr);
 kodi_shader_platform::InitFileSystem();
 CServiceBroker::CreateLogging();
 bool ok=false;
 {
  Application app;
  const bool started=app.Start();
  if(started)ok=app.Run();
  const bool clean=app.Stop();
  ok=ok&&clean;
 }
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 kodi_shader_platform::ShutdownFileSystem();
 GX2GL_DeleteContext(context);
 WHBProcShutdown();
 OSReport("KODI_LOCAL_APP_%s rc=%u (no general file browser, audio, network or physical verification)\n",ok?"PASS":"FAIL",ok?0u:1u);
 return ok?0:1;
}
