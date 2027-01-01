// SPDX-License-Identifier: GPL-2.0-or-later
// Diagnostica AV prebufferizzata. Non modifica l'app locale originale.
#include "app_settings.hpp"
#include "display.hpp"
#include "screen.hpp"
#include "local_playback.h"
#include "video_presenter.h"
#include "shader_platform.hpp"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include "pixel_oracle.h"
#include "ax_pcm.hpp"
#include "av_clock.hpp"
#include <gl/gl.h>
#include <gx2gl/present.h>
#include <gx2gl/shader_cache.h>
#include <coreinit/debug.h>
#include <coreinit/time.h>
#include <coreinit/thread.h>
#include <proc_ui/procui.h>
#include <sndcore2/core.h>
#include <whb/proc.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <vector>
namespace {
using kodi_local_app::AppSettings;
using kodi_local_app::Display;
using kodi_gui_image_local::Screen;
using kodi_gui_image_local::Request;
using kodi_video_present::VideoPresenter;
using namespace kodi_local_playback;
using namespace kodiwiiu;
using namespace kodiwiiu::avdiag;
using Clock=std::chrono::steady_clock;
constexpr char fixturePath[]="fs:/vol/content/xbt-fixtures";
bool Running(){return WHBProcIsRunning()&&ProcUIInForeground();}
class Diagnostic {
 AppSettings settings;
 Display menu;
 Screen screen;
 VideoPresenter video;
 std::array<Display,VideoFrames> surfaces;
 std::array<GLuint,VideoFrames> textures{};
 std::array<std::array<std::uint32_t,3>,VideoFrames> crc{};
 bool settingsLive{},menuLive{},screenLive{},videoLive{},audioLive{};
 unsigned surfaceCount{},rendered{},session{};
 int64_t epoch{};
 Clock::time_point started=Clock::now();
 unsigned Time()const{return unsigned(std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now()-started).count())+1000;}
 bool Menu(){
  if(!screen.Process(Time())||!screen.Render())return false;
  constexpr int xs[]={90,213,336,90,213,336};constexpr int ys[]={150,150,150,330,330,330};
  constexpr unsigned char expected[][4]={{200,20,90,255},{50,210,110,255},{30,180,210,255},{31,13,7,255},{96,160,224,255},{220,90,30,255}};
  unsigned maxError=0;glBindFramebuffer(GL_FRAMEBUFFER,menu.Framebuffer());
  for(unsigned i=0;i<6;++i){std::array<unsigned char,4> got{};glReadPixels(xs[i],ys[i],1,1,GL_RGBA,GL_UNSIGNED_BYTE,got.data());
   for(unsigned c=0;c<4;++c)maxError=std::max(maxError,unsigned(std::abs(int(got[c])-int(expected[i][c]))));}
  if(glGetError()!=GL_NO_ERROR||maxError>3||!menu.Present())return false;
  OSReport("KODI_AVDIAG_MENU session=%u samples=6 max_error=%u mirror=1\n",session,maxError);return true;
 }
 bool TapPlay(int64_t at){
  if(!screen.InjectSyntheticTouch(true,200,240,at)||!screen.InjectSyntheticTouch(false,0,0,at+100000000LL)||screen.Consume()!=Request::PlayLocal||screen.Consume()!=Request::None)return false;
  OSReport("KODI_AVDIAG_TOUCH session=%u play=1 real_route=1\n",session);return true;
 }
 static PresentDecision Receive(void* self,const DecodedFrameView& f){return static_cast<Diagnostic*>(self)->Render(f);}
 PresentDecision Render(const DecodedFrameView& f){
  if(!Running()||f.index!=rendered||f.index>=VideoFrames||f.pts_us!=int64_t(f.index)*FrameUs||f.duration_us!=FrameUs||f.format!=PixelFormat::YUV420P||!f.plane[0]||!f.plane[1]||!f.plane[2])return PresentDecision::Failed;
  const unsigned i=f.index;
  if(!video.Present(f,surfaces[i].Framebuffer(),Display::Width,Display::Height))return PresentDecision::Failed;
  std::vector<uint8_t> rgba(size_t(Display::Width)*Display::Height*4);
  glBindFramebuffer(GL_FRAMEBUFFER,surfaces[i].Framebuffer());
  GLint tex=0;glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME,&tex);
  if(tex<=0||GLuint(tex)!=textures[i])return PresentDecision::Failed;
  glReadPixels(0,0,Display::Width,Display::Height,GL_RGBA,GL_UNSIGNED_BYTE,rgba.data());
  const unsigned error=kodi_video_present::PixelError(f,rgba.data(),Display::Width,Display::Height);
  if(glGetError()!=GL_NO_ERROR||error>3)return PresentDecision::Failed;
  crc[i]={f.crc[0],f.crc[1],f.crc[2]};++rendered;
  OSReport("KODI_AVDIAG_PIXELS session=%u index=%u pixels=%u max_error=%u texture=%u\n",session,i,unsigned(Display::Width*Display::Height),error,textures[i]);
  OSReport("KODI_AVDIAG_PREBUFFER session=%u index=%u pts=%u crc=%08x,%08x,%08x\n",session,i,unsigned(f.pts_us),f.crc[0],f.crc[1],f.crc[2]);
  return PresentDecision::Continue;
 }
 bool Prepare(){
  rendered=0;
  const auto r=PlayFixture(Receive,this);
  const bool pass=r.status==PlaybackStatus::Complete&&rendered==VideoFrames&&r.presented==VideoFrames&&r.decoded==VideoFrames&&r.reused==6&&r.ffmpeg_rc==0&&r.held_after_decoder_close&&r.pool_released;
  OSReport("KODI_AVDIAG_DECODE session=%u ok=%u decoded=%u rendered=%u retained=%u released=%u\n",session,unsigned(pass),r.decoded,rendered,unsigned(r.held_after_decoder_close),unsigned(r.pool_released));
  return pass;
 }
 bool CloseAudio(bool abort){
  if(!audioLive)return true;
  const bool stopped=!abort||audio_abort();
  const bool pollRejected=!abort||audio_poll().state==pcm::State::error;
  const bool closed=audio_close()&&!AXIsInit();audioLive=false;
  OSReport("KODI_AVDIAG_AUDIO_CLOSE session=%u abort=%u stopped=%u poll_error=%u closed=%u\n",session,unsigned(abort),unsigned(stopped),unsigned(abort&&pollRejected),unsigned(closed));
  return stopped&&pollRejected&&closed;
 }
 bool BeginAudio(){
  std::vector<std::int16_t> pcm(Frames*2);pcm[2*4800]=1234;pcm[2*12000+1]=-2345;
  if(!audio_start(pcm.data(),Frames,Rate,2))return false;
  audioLive=true;std::vector<std::int16_t>().swap(pcm);return true;
 }
 bool Play(bool cancel){
  if(!settings.PlaybackEnabled()||!Prepare()||!Running()||!BeginAudio())return false;
  Timeline timeline;
  const OSTime boot=OSGetTime();
  for(unsigned i=0;i<VideoFrames;++i){
   AudioSnapshot before{};
   // La sottomissione di frame0 è permessa con AX pendente all'offset zero.
   // Gli altri frame attendono soltanto il clock realmente osservato.
   if(cancel&&i==2){
    // L'azione Back autentica è generata all'offset del terzo frame,
    // non tramite modifica diretta dello stato di playback.
    while(Running()&&OSTicksToMilliseconds(OSGetTime()-boot)<5000){
     before=audio_poll();if(!timeline.observe(before)||timeline.drained||before.consumed>=(i+1)*FrameSamples)break;
     if(before.consumed>=i*FrameSamples){
      if(!screen.InjectSyntheticTouch(true,640,240,epoch+5000000000LL)||!screen.InjectSyntheticTouch(false,0,0,epoch+5100000000LL)||screen.Consume()!=Request::Back||screen.Consume()!=Request::None){CloseAudio(true);return false;}
      OSReport("KODI_AVDIAG_TOUCH session=%u back=1 real_route=1 consumed=%u\n",session,before.consumed);
      if(!CloseAudio(true)||timeline.presented!=2||!Menu())return false;
      OSReport("KODI_AVDIAG_SESSION session=%u stop=1 presented=2\n",session);return true;
     }
     OSSleepTicks(OSMillisecondsToTicks(1));
    }
    CloseAudio(true);return false;
   }
   bool due=false;
   while(Running()&&OSTicksToMilliseconds(OSGetTime()-boot)<5000){
    before=audio_poll();const auto d=timeline.before(before,i,int64_t(i)*FrameUs,FrameUs);
    if(d==Decision::Due){due=true;break;}if(d!=Decision::Wait)break;
    OSSleepTicks(OSMillisecondsToTicks(1));
   }
   if(!due){OSReport("KODI_AVDIAG_LATE session=%u index=%u sample=%u stage=before\n",session,i,before.consumed);CloseAudio(true);return false;}
   if(!surfaces[i].Present()){CloseAudio(true);return false;}
   const auto after=audio_poll();
   if(!timeline.after(after)){OSReport("KODI_AVDIAG_LATE session=%u index=%u sample=%u stage=after\n",session,i,after.consumed);CloseAudio(true);return false;}
   OSReport("KODI_AVDIAG_BEFORE session=%u index=%u sample=%u left=%u right=%u clock=%u delay=%u\n",session,i,before.consumed,before.left,before.right,unsigned(before.clock_us),before.delay_frames);
   OSReport("KODI_AVDIAG_AFTER session=%u index=%u sample=%u left=%u right=%u clock=%u delay=%u\n",session,i,after.consumed,after.left,after.right,unsigned(after.clock_us),after.delay_frames);
   OSReport("KODI_AVDIAG_PRESENT session=%u index=%u texture=%u pts=%u crc=%08x,%08x,%08x mirror=1\n",session,i,textures[i],i*FrameUs,crc[i][0],crc[i][1],crc[i][2]);
  }
  while(Running()&&OSTicksToMilliseconds(OSGetTime()-boot)<5000){
   const auto a=audio_poll();
   if(timeline.complete(a)){
    OSReport("KODI_AVDIAG_DRAIN session=%u consumed=%u left=%u right=%u clock=%u delay=%u\n",session,a.consumed,a.left,a.right,unsigned(a.clock_us),a.delay_frames);
    if(!CloseAudio(false)||!Menu())return false;
    OSReport("KODI_AVDIAG_SESSION session=%u stop=0 presented=8\n",session);return true;
   }
   if(timeline.fault)break;
   OSSleepTicks(OSMillisecondsToTicks(1));
  }
  CloseAudio(true);return false;
 }
public:
 bool Start(){
  settingsLive=settings.Start();if(!settingsLive||!settings.PlaybackEnabled()||settings.AutoPlay())return false;
  menuLive=menu.Start();if(!menuLive)return false;
  screenLive=screen.Init(menu.Framebuffer(),Display::Width,Display::Height,fixturePath);if(!screenLive)return false;
  videoLive=video.Init();if(!videoLive||!Menu())return false;
  for(unsigned i=0;i<VideoFrames;++i){if(!surfaces[i].Start())return false;++surfaceCount;
   glBindFramebuffer(GL_FRAMEBUFFER,surfaces[i].Framebuffer());GLint tex=0;glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME,&tex);
   if(tex<=0||glGetError()!=GL_NO_ERROR||std::find(textures.begin(),textures.begin()+i,GLuint(tex))!=textures.begin()+i)return false;
   textures[i]=GLuint(tex);
  }
  OSReport("KODI_AVDIAG_START surfaces=8 logical=854x480 rate=48000 frames=15360 prebuffered=1\n");return true;
 }
 bool Run(){
  if(!Running()||!screen.Poll()||screen.Consume()!=Request::None)return false;
  epoch=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch()).count();
  if(epoch<0||epoch>std::numeric_limits<int64_t>::max()-8000000000LL||!screen.InjectSyntheticTouch(false,0,0,epoch)||screen.Consume()!=Request::None)return false;
  session=1;if(!TapPlay(epoch+1000000000LL)||!Play(false))return false;
  session=2;if(!TapPlay(epoch+3000000000LL)||!Play(true))return false;
  return true;
 }
 bool Stop(){
  bool ok=CloseAudio(true);
  while(surfaceCount){--surfaceCount;const bool a=surfaces[surfaceCount].Stop();ok=ok&&a;}
  if(videoLive){const bool a=video.Shutdown();ok=ok&&a;videoLive=false;}
  if(screenLive){const bool a=screen.Shutdown();ok=ok&&a;screenLive=false;}
  if(menuLive){const bool a=menu.Stop();ok=ok&&a;menuLive=false;}
  if(settingsLive){const bool a=settings.Stop();ok=ok&&a;settingsLive=false;}
  OSReport("KODI_AVDIAG_TEARDOWN clean=%u\n",unsigned(ok));return ok;
 }
};
}
int main(){
 static_assert(sizeof(void*)==4&&__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big endian");
 WHBProcInit();auto ctx=GX2GL_CreateContext();
 if(!ctx||GX2GL_MakeCurrent(ctx)!=0){if(ctx)GX2GL_DeleteContext(ctx);WHBProcShutdown();return 1;}
 GX2GL_SetShaderCacheDirectory(nullptr);kodi_shader_platform::InitFileSystem();CServiceBroker::CreateLogging();
 bool ok=false;{Diagnostic gate;if(gate.Start())ok=gate.Run();const bool clean=gate.Stop();ok=ok&&clean;}
 CServiceBroker::DestroyLogging();spdlog::shutdown();kodi_shader_platform::ShutdownFileSystem();GX2GL_DeleteContext(ctx);WHBProcShutdown();
 OSReport("KODI_AVDIAG_%s rc=%u (prebuffered submissions only; no physical AV sync)\n",ok?"PASS":"FAIL",ok?0u:1u);return ok?0:1;
}
