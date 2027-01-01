// SPDX-License-Identifier: GPL-2.0-or-later
// Diagnostica AV prebufferizzata. Non modifica l'app locale originale.
#include "app_settings.hpp"
#include "av_display.hpp"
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
 std::array<GLuint,VideoFrames> textures{};
 std::array<std::vector<uint8_t>,VideoFrames> retained;
 GLuint originalTexture{};
 std::array<std::array<std::uint32_t,3>,VideoFrames> crc{};
 bool settingsLive{},menuLive{},screenLive{},videoLive{},audioLive{};
 unsigned rendered{},session{};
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
  if(!Running()||f.index!=rendered||f.index>=VideoFrames||f.pts_us!=int64_t(f.index)*FrameUs||f.duration_us!=FrameUs||f.format!=PixelFormat::YUV420P||!f.plane[0]||!f.plane[1]||!f.plane[2]){OSReport("KODI_AVDIAG_STAGE_FAIL session=%u index=%u stage=frame\n",session,f.index);return PresentDecision::Failed;}
  const unsigned i=f.index;
  GLint preProgram=0,preVao=0,preFbo=0;glGetIntegerv(GL_CURRENT_PROGRAM,&preProgram);glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&preVao);glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&preFbo);
  const GLenum preGl=glGetError();OSReport("KODI_AVDIAG_STATE session=%u index=%u phase=before program=%u vao=%u fbo=%u gl=%x\n",session,i,unsigned(preProgram),unsigned(preVao),unsigned(preFbo),unsigned(preGl));
  if(preGl!=GL_NO_ERROR||preProgram||preFbo)return PresentDecision::Failed;
  if(!video.Present(f,menu.Framebuffer(),Display::Width,Display::Height)){OSReport("KODI_AVDIAG_STAGE_FAIL session=%u index=%u stage=render\n",session,i);return PresentDecision::Failed;}
  GLint postProgram=0,postVao=0,postFbo=0;glGetIntegerv(GL_CURRENT_PROGRAM,&postProgram);glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&postVao);glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&postFbo);
  const GLenum postGl=glGetError();OSReport("KODI_AVDIAG_STATE session=%u index=%u phase=after program=%u vao=%u fbo=%u gl=%x\n",session,i,unsigned(postProgram),unsigned(postVao),unsigned(postFbo),unsigned(postGl));
  if(postGl!=GL_NO_ERROR)return PresentDecision::Failed;
  auto& rgba=retained[i];rgba.resize(size_t(Display::Width)*Display::Height*4);
  glBindFramebuffer(GL_FRAMEBUFFER,menu.Framebuffer());
  GLint tex=0;glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME,&tex);
  if(tex<=0||GLuint(tex)!=originalTexture){OSReport("KODI_AVDIAG_STAGE_FAIL session=%u index=%u stage=render_target got=%u expected=%u\n",session,i,unsigned(tex),originalTexture);return PresentDecision::Failed;}
  glReadPixels(0,0,Display::Width,Display::Height,GL_RGBA,GL_UNSIGNED_BYTE,rgba.data());
  const unsigned error=kodi_video_present::PixelError(f,rgba.data(),Display::Width,Display::Height);
  const GLenum gl=glGetError();
  // Ripristina la coppia read/draw FBO originale del presenter dopo la lettura.
  // Non disegna, non presenta e non cambia i pixel o il clock AX.
  glBindFramebuffer(GL_FRAMEBUFFER,0);
  GLint restoredDraw=-1,restoredRead=-1;
  glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&restoredDraw);glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&restoredRead);
  const GLenum restoreGl=glGetError();
  OSReport("KODI_AVDIAG_READBACK_RESTORE session=%u index=%u draw=%u read=%u gl=%x\n",session,i,unsigned(restoredDraw),unsigned(restoredRead),unsigned(restoreGl));
  if(gl!=GL_NO_ERROR||error>3||restoreGl!=GL_NO_ERROR||restoredDraw||restoredRead){
   const bool stale=i&&rgba==retained[i-1];
   OSReport("KODI_AVDIAG_STAGE_FAIL session=%u index=%u stage=pixels max=%u gl=%x previous_exact=%u restore_gl=%x\n",session,i,error,unsigned(gl),unsigned(stale),unsigned(restoreGl));return PresentDecision::Failed;
  }
  // Nessuna presentazione prima di AX: conserva solo il risultato reale verificato.
  crc[i]={f.crc[0],f.crc[1],f.crc[2]};++rendered;
  OSReport("KODI_AVDIAG_PIXELS session=%u index=%u pixels=%u max_error=%u texture=%u\n",session,i,unsigned(Display::Width*Display::Height),error,originalTexture);
  OSReport("KODI_AVDIAG_PREBUFFER session=%u index=%u pts=%u crc=%08x,%08x,%08x\n",session,i,unsigned(f.pts_us),f.crc[0],f.crc[1],f.crc[2]);
  // Solo confine frame nativo, verificato nel gate offscreen separato.
  // Non disegnare o fare il mirror del video prima del clock AX.
  if(audioLive)return PresentDecision::Failed;
  const int boundary=GX2GL_Present();
  const GLenum boundaryGl=glGetError();
  OSReport("KODI_AVDIAG_BOUNDARY session=%u index=%u rc=%d gl=%x video_mirror=0\n",session,i,boundary,unsigned(boundaryGl));
  return boundary==0&&boundaryGl==GL_NO_ERROR?PresentDecision::Continue:PresentDecision::Failed;
 }
 bool Upload(){
  // Le texture sono allocate soltanto dopo la decodifica/renderer originale.
  // Un solo FBO, una sola mirror shader program. Ripristinare sempre il
  // color attachment originale prima di menu o renderer.
  if(!textures[0])glGenTextures(VideoFrames,textures.data());
  GLint draw=0,read=0,active=0,bound=0,packBuffer=0,unpackBuffer=0,viewport[4]{};
  constexpr GLenum stores[]={GL_PACK_ALIGNMENT,GL_UNPACK_ALIGNMENT,GL_PACK_ROW_LENGTH,GL_UNPACK_ROW_LENGTH,GL_PACK_SKIP_ROWS,GL_UNPACK_SKIP_ROWS,GL_PACK_SKIP_PIXELS,GL_UNPACK_SKIP_PIXELS};
  GLint oldStores[8]{};
  glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&draw);glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&read);glGetIntegerv(GL_ACTIVE_TEXTURE,&active);
  glActiveTexture(GL_TEXTURE0);glGetIntegerv(GL_TEXTURE_BINDING_2D,&bound);
  glGetIntegerv(GL_PIXEL_PACK_BUFFER_BINDING,&packBuffer);glGetIntegerv(GL_PIXEL_UNPACK_BUFFER_BINDING,&unpackBuffer);glGetIntegerv(GL_VIEWPORT,viewport);
  for(unsigned i=0;i<8;++i)glGetIntegerv(stores[i],&oldStores[i]);
  if(glGetError()!=GL_NO_ERROR){glActiveTexture(GLenum(active));return false;}
  glBindBuffer(GL_PIXEL_PACK_BUFFER,0);glBindBuffer(GL_PIXEL_UNPACK_BUFFER,0);
  for(unsigned i=0;i<8;++i)glPixelStorei(stores[i],i<2?4:0);
  glBindFramebuffer(GL_FRAMEBUFFER,menu.Framebuffer());glViewport(0,0,Display::Width,Display::Height);
  std::vector<uint8_t> readback(size_t(Display::Width)*Display::Height*4);
  bool good=true;
  for(unsigned i=0;i<VideoFrames;++i){
   if(!textures[i]||textures[i]==originalTexture||std::find(textures.begin(),textures.begin()+i,textures[i])!=textures.begin()+i||retained[i].size()!=readback.size()){good=false;break;}
   glBindTexture(GL_TEXTURE_2D,textures[i]);
   if(session==1){
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,Display::Width,Display::Height,0,GL_RGBA,GL_UNSIGNED_BYTE,retained[i].data());
   }else glTexSubImage2D(GL_TEXTURE_2D,0,0,0,Display::Width,Display::Height,GL_RGBA,GL_UNSIGNED_BYTE,retained[i].data());
   if(glGetError()!=GL_NO_ERROR){OSReport("KODI_AVDIAG_STAGE_FAIL session=%u index=%u stage=upload\n",session,i);good=false;break;}
   glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,textures[i],0);
   GLint tex=0;glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME,&tex);
   if(GLuint(tex)!=textures[i]||glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE){OSReport("KODI_AVDIAG_STAGE_FAIL session=%u index=%u stage=upload_fbo\n",session,i);good=false;break;}
   glFinish();glReadPixels(0,0,Display::Width,Display::Height,GL_RGBA,GL_UNSIGNED_BYTE,readback.data());
   unsigned differences=0;for(size_t k=0;k<readback.size();++k)differences+=readback[k]!=retained[i][k];
   const GLenum gl=glGetError();
   OSReport("KODI_AVDIAG_UPLOAD session=%u index=%u texture=%u bytes=%u differences=%u gl=%x\n",session,i,textures[i],unsigned(readback.size()),differences,unsigned(gl));
   if(differences||gl!=GL_NO_ERROR){good=false;break;}
   std::vector<uint8_t>().swap(retained[i]);
  }
  glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,originalTexture,0);
  GLint restored=0;glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME,&restored);
  const bool attachmentOk=GLuint(restored)==originalTexture&&glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE&&glGetError()==GL_NO_ERROR;
  glBindFramebuffer(GL_DRAW_FRAMEBUFFER,GLuint(draw));glBindFramebuffer(GL_READ_FRAMEBUFFER,GLuint(read));glViewport(viewport[0],viewport[1],viewport[2],viewport[3]);
  glBindTexture(GL_TEXTURE_2D,GLuint(bound));glActiveTexture(GLenum(active));
  glBindBuffer(GL_PIXEL_PACK_BUFFER,GLuint(packBuffer));glBindBuffer(GL_PIXEL_UNPACK_BUFFER,GLuint(unpackBuffer));
  for(unsigned i=0;i<8;++i)glPixelStorei(stores[i],oldStores[i]);
  const bool stateOk=glGetError()==GL_NO_ERROR;
  OSReport("KODI_AVDIAG_UPLOAD_RESTORE session=%u texture=%u ok=%u\n",session,originalTexture,unsigned(attachmentOk&&stateOk));
  return good&&attachmentOk&&stateOk;
 }
 bool Prepare(){
  rendered=0;
  const auto r=PlayFixture(Receive,this);
  const bool pass=r.status==PlaybackStatus::Complete&&rendered==VideoFrames&&r.presented==VideoFrames&&r.decoded==VideoFrames&&r.reused==6&&r.ffmpeg_rc==0&&r.held_after_decoder_close&&r.pool_released;
  OSReport("KODI_AVDIAG_DECODE session=%u ok=%u decoded=%u rendered=%u retained=%u released=%u\n",session,unsigned(pass),r.decoded,rendered,unsigned(r.held_after_decoder_close),unsigned(r.pool_released));
  return pass&&Upload();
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
   if(!menu.PresentTexture(textures[i])){CloseAudio(true);return false;}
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
  glBindFramebuffer(GL_FRAMEBUFFER,menu.Framebuffer());GLint tex=0;
  glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME,&tex);
  if(tex<=0||glGetError()!=GL_NO_ERROR)return false;
  originalTexture=GLuint(tex);glBindFramebuffer(GL_FRAMEBUFFER,0);
  OSReport("KODI_AVDIAG_START surfaces=1 texture=%u logical=854x480 rate=48000 frames=15360 prebuffered=1\n",originalTexture);return true;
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
  if(std::any_of(textures.begin(),textures.end(),[](GLuint t){return t!=0;})){glDeleteTextures(VideoFrames,textures.data());for(auto& t:textures){if(t&&glIsTexture(t)!=GL_FALSE)ok=false;t=0;}if(glGetError()!=GL_NO_ERROR)ok=false;}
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
