#include "ax_pcm.hpp"
#include <coreinit/cache.h>
#include <coreinit/debug.h>
#include <coreinit/thread.h>
#include <coreinit/time.h>
#include <sndcore2/core.h>
#include <sndcore2/voice.h>
#include <atomic>
#include <cstdlib>
#include <cstring>
#include <malloc.h>
namespace kodiwiiu {
namespace {
struct Session {
  OSThread* owner{};
  unsigned affinity{};
  bool ax_owned{},callback{},aborted{},started{};
  AXVoice* voices[2]{};
  std::int16_t* planes[2]{};
  pcm::Clock clock{};
} session;
std::atomic<unsigned> callbacks{0};
void on_frame(){callbacks.fetch_add(1,std::memory_order_relaxed);}
bool same_thread(){return session.owner&&OSGetCurrentThread()==session.owner;}
void pause_ms(unsigned n){OSSleepTicks(OSMillisecondsToTicks(n));}
bool protect(AXVoice* voice,bool begin){
  for(unsigned i=0;i<100;++i){
    const int rc=begin?AXVoiceBegin(voice):AXVoiceEnd(voice);
    if(begin?rc>0:rc==0)return true;
    if(rc!=-2)return false;
    pause_ms(1);
  }
  return false;
}
bool configure(unsigned channel,unsigned frames){
  AXVoice* voice=session.voices[channel];
  if(!voice||!protect(voice,true))return false;
  AXVoiceDeviceMixData mix[6]{};
  mix[channel].bus[0].volume=0x8000;
  AXVoiceOffsets off{};
  off.dataType=AX_VOICE_FORMAT_LPCM16;off.loopingEnabled=AX_VOICE_LOOP_DISABLED;
  off.loopOffset=0;off.endOffset=frames-1;off.currentOffset=0;off.data=session.planes[channel];
  AXVoiceVeData ve{};ve.volume=0x8000;
  AXSetVoiceType(voice,0);AXSetVoiceVe(voice,&ve);
  const bool tv=AXSetVoiceDeviceMix(voice,AX_DEVICE_TYPE_TV,0,mix)==AX_RESULT_SUCCESS;
  const bool drc=AXSetVoiceDeviceMix(voice,AX_DEVICE_TYPE_DRC,0,mix)==AX_RESULT_SUCCESS;
  const bool ratio=AXSetVoiceSrcRatio(voice,1.0f)==AX_VOICE_RATIO_RESULT_SUCCESS;
  // 48 kHz native: skip conversion completely, not even linear interpolation.
  AXSetVoiceSrcType(voice,AX_VOICE_SRC_TYPE_NONE);
  AXSetVoiceOffsets(voice,&off);
  AXSetVoiceLoop(voice,AX_VOICE_LOOP_DISABLED);
  AXSetVoiceState(voice,AX_VOICE_STATE_STOPPED);
  const bool ended=protect(voice,false);
  AXVoiceOffsets read{};
  AXGetVoiceOffsets(voice,&read);
  return tv&&drc&&ratio&&ended&&read.dataType==off.dataType&&read.loopingEnabled==off.loopingEnabled&&
    read.loopOffset==0&&read.currentOffset==0&&read.endOffset==off.endOffset&&read.data==off.data;
}
bool stop_voices(){
  for(auto* voice:session.voices)if(voice)AXSetVoiceState(voice,AX_VOICE_STATE_STOPPED);
  for(unsigned i=0;i<100;++i){
    bool active=false;for(auto* voice:session.voices)if(voice&&AXIsVoiceRunning(voice))active=true;
    if(!active)return true;
    pause_ms(1);
  }
  return false;
}
}
bool audio_start(const std::int16_t* pcm_data,unsigned frames,unsigned sample_rate,unsigned channels){
  if(session.owner||!pcm_data||!pcm::shape(sample_rate,channels,frames)||AXIsInit())return false;
  session.owner=OSGetCurrentThread();
  if(!session.owner)return false;
  session.affinity=OSGetThreadAffinity(session.owner);
  if(!session.affinity||!OSSetThreadAffinity(session.owner,OS_THREAD_ATTRIB_AFFINITY_CPU1)){
    session={};return false;
  }
  // Alignment and padded allocation allow an exact flush of both complete planes.
  const unsigned bytes=(frames*sizeof(std::int16_t)+63)&~63u;
  for(auto*& p:session.planes){p=static_cast<std::int16_t*>(memalign(64,bytes));if(!p){audio_close();return false;}std::memset(p,0,bytes);}
  if(!pcm::planar(pcm_data,session.planes[0],session.planes[1],frames)){audio_close();return false;}
  for(auto* p:session.planes)DCFlushRange(p,bytes);
  AXInitParams params{};params.renderer=AX_INIT_RENDERER_48KHZ;params.pipeline=AX_INIT_PIPELINE_SINGLE;
  AXInitWithParams(&params);session.ax_owned=AXIsInit();
  if(!session.ax_owned||AXGetInputSamplesPerSec()!=pcm::rate){audio_close();return false;}
  const unsigned quantum=AXGetInputSamplesPerFrame();
  if(!quantum||quantum>1024||frames<4*quantum){audio_close();return false;}
  session.clock.total=frames;session.clock.quantum=quantum;
  callbacks.store(0,std::memory_order_relaxed);
  session.callback=AXRegisterAppFrameCallback(on_frame)==AX_RESULT_SUCCESS;
  if(!session.callback){audio_close();return false;}
  for(unsigned i=0;i<2;++i){
    session.voices[i]=AXAcquireVoice(31,nullptr,nullptr);
    if(!session.voices[i]||!configure(i,frames)){audio_close();return false;}
  }
  if(session.voices[0]==session.voices[1]){audio_close();return false;}
  OSReport("KODI_WIIU_AX_PCM_READY rate=%u quantum=%u frames=%u voices=2 src=none tv=1 drc=1 loop=0 left=%08x right=%08x\n",
    pcm::rate,quantum,frames,pcm::hash(session.planes[0],frames),pcm::hash(session.planes[1],frames));
  // Start in the same pinned thread. Readback proves both actually advance;
  // a scheduler skew greater than two AX quanta fails rather than extrapolates.
  AXSetVoiceState(session.voices[0],AX_VOICE_STATE_PLAYING);
  AXSetVoiceState(session.voices[1],AX_VOICE_STATE_PLAYING);
  session.started=true;
  return true;
}
AudioSnapshot audio_poll(){
  if(!same_thread()||session.aborted||!session.started)return {pcm::State::error,0,0,0,0,0,0,0,0,0};
  AXVoiceOffsets off[2]{};
  bool active[2]{};
  for(unsigned i=0;i<2;++i){
    // Avoid reading an offset from before a mixer update and the state
    // from after it. Retry only an observed transition, never synthesize.
    bool stable=false;
    for(unsigned attempt=0;attempt<4;++attempt){
      const bool before=AXIsVoiceRunning(session.voices[i]);
      AXGetVoiceOffsets(session.voices[i],&off[i]);active[i]=AXIsVoiceRunning(session.voices[i]);
      if(before==active[i]){stable=true;break;}
    }
    if(!stable)session.clock.state=pcm::State::error;
    if(off[i].data!=session.planes[i]||off[i].dataType!=AX_VOICE_FORMAT_LPCM16||
       off[i].loopingEnabled!=AX_VOICE_LOOP_DISABLED||off[i].endOffset!=session.clock.total-1||off[i].loopOffset)
      session.clock.state=pcm::State::error;
  }
  auto& c=session.clock;
  const auto status=c.update({off[0].currentOffset,off[1].currentOffset,active[0],active[1]});
  return {status,c.total,c.left,c.right,c.samples,callbacks.load(std::memory_order_relaxed),c.updates,c.quantum,c.time_us(),c.delay_frames()};
}
bool audio_abort(){
  if(!same_thread())return false;
  session.aborted=true;
  return stop_voices();
}
bool audio_close(){
  if(!session.owner)return true;
  if(!same_thread())return false;
  bool ok=true;
  if(session.ax_owned){
    ok=stop_voices();
    if(session.callback){
      if(AXDeregisterAppFrameCallback(on_frame)!=AX_RESULT_SUCCESS)ok=false;
      pause_ms(20);const unsigned before=callbacks.load(std::memory_order_relaxed);
      pause_ms(20);if(callbacks.load(std::memory_order_relaxed)!=before)ok=false;
    }
    // No PCM is freed until owned mixer has shut down, even on failure.
    AXVoice* previous=nullptr;
    for(auto*& voice:session.voices)if(voice){if(voice!=previous)AXFreeVoice(voice);previous=voice;voice=nullptr;}
    AXQuit();
    if(AXIsInit())return false; // keep buffer ownership on incomplete shutdown
  }
  for(auto*& p:session.planes){std::free(p);p=nullptr;}
  const bool restored=OSSetThreadAffinity(session.owner,session.affinity);
  session={};
  return ok&&restored;
}
}
