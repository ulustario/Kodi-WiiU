// SPDX-License-Identifier: GPL-2.0-or-later
#include "finite_audio.hpp"
#include "ax_pcm.hpp"
#include "fixture_audio.hpp"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <iterator>
#include <vector>
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/log.h>
}
#ifdef KODI_FFAX_HOST
#define REPORT std::printf
#else
#include <coreinit/debug.h>
#include <coreinit/time.h>
#include <coreinit/thread.h>
#include <proc_ui/procui.h>
#include <sndcore2/core.h>
#include <whb/proc.h>
#include <whb/log_cafe.h>
#define REPORT OSReport
#endif
namespace {
using namespace kodiwiiu;
using namespace kodiwiiu::audioff;
using namespace kodi_ffaudio_fixture;
constexpr unsigned Frames=15360,Samples=Frames*2;
std::int16_t reference(unsigned i){return i==2*4800?1234:i==2*12000+1?-2345:0;}
template<std::size_t N> std::vector<std::uint8_t> bytes(const std::uint8_t (&a)[N]){return {a,a+N};}
std::uint32_t hash_bytes(const std::vector<std::uint8_t>& b){std::uint32_t h=2166136261u;for(auto v:b)h=(h^v)*16777619u;return h;}
std::vector<std::uint8_t> fixture(Codec c){
  if(c==Codec::aac)return bytes(aac);
  auto b=c==Codec::pcm_le?bytes(pcm_le_prefix):bytes(pcm_be_prefix);
  for(unsigned i=0;i<Samples;++i){const auto v=static_cast<std::uint16_t>(reference(i));
    b.push_back(static_cast<std::uint8_t>(c==Codec::pcm_be?v>>8:v&255));
    b.push_back(static_cast<std::uint8_t>(c==Codec::pcm_be?v&255:v>>8));}
  return b;
}
const char* name(Codec c){return c==Codec::aac?"aac":c==Codec::pcm_le?"pcm_le":"pcm_be";}
bool decode(Codec c,DecodedAudio& a){
  auto input=fixture(c);
  const auto wanted=c==Codec::aac?aac_m4a_fnv:c==Codec::pcm_le?pcm_mov_fnv:pcm_be_mov_fnv;
  if(hash_bytes(input)!=wanted||!decode_audio_mp4(input.data(),input.size(),a)||a.codec!=c||a.rate!=48000||a.channels!=2||a.frames!=Frames||a.pcm.size()!=Samples||a.first_pts_samples!=0||a.last_end_samples!=Frames||a.decoded_blocks!=15||a.packets!=(c==Codec::aac?16u:15u))return false;
  std::vector<std::uint8_t>().swap(input);
  unsigned errors=0;std::size_t sparse=0;
  for(unsigned i=0;i<Samples;++i){int ref=reference(i);if(c==Codec::aac){ref=0;if(sparse<std::size(aac_expected)&&aac_expected[sparse].index==i)ref=aac_expected[sparse++].value;}
    errors+=a.pcm[i]!=ref;}
  if(errors||(c==Codec::aac&&sparse!=std::size(aac_expected)))return false;
  std::vector<std::int16_t> left(Frames),right(Frames);
  if(!pcm::planar(a.pcm.data(),left.data(),right.data(),Frames))return false;
  REPORT("KODI_FFAX_DECODE codec=%s rate=48000 frames=15360 errors=0 left=%08x right=%08x\n",name(c),pcm::hash(left.data(),Frames),pcm::hash(right.data(),Frames));
  return true;
}
#ifndef KODI_FFAX_HOST
bool play(Codec c,bool interrupt){
  const OSTime boot=OSGetTime();
  while(WHBProcIsRunning()&&!ProcUIInForeground()&&OSTicksToMilliseconds(OSGetTime()-boot)<5000)
    OSSleepTicks(OSMillisecondsToTicks(10));
  if(!WHBProcIsRunning()||!ProcUIInForeground())return false;
  DecodedAudio a;if(!decode(c,a))return false;
  if(!audio_start(a.pcm.data(),a.frames,a.rate,a.channels)){audio_close();return false;}
  // Il sink possiede ora le due copie PCM allineate native, il vettore
  // decodificato viene distrutto prima della prima osservazione AX.
  a=DecodedAudio{};
  const OSTime since=OSGetTime();unsigned last=0;
  bool progress=false,ended=false,good=true,aborted=false;
  while(WHBProcIsRunning()&&ProcUIInForeground()&&OSTicksToMilliseconds(OSGetTime()-since)<5000){
    const auto now=audio_poll();
    if(now.state==pcm::State::error||now.frames!=Frames||now.consumed>Frames||now.consumed<last||now.clock_us!=std::uint64_t(now.consumed)*1000000/48000||now.delay_frames!=Frames-now.consumed){good=false;break;}
    if(!progress&&now.state==pcm::State::playing&&now.consumed>0&&now.callback_count){
      progress=true;REPORT("KODI_FFAX_PROGRESS codec=%s consumed=%u left=%u right=%u clock=%u delay=%u callbacks=%u\n",name(c),now.consumed,now.left,now.right,static_cast<unsigned>(now.clock_us),now.delay_frames,now.callback_count);
      if(interrupt){aborted=audio_abort();ended=aborted&&audio_poll().state==pcm::State::error;REPORT("KODI_FFAX_ABORT codec=%s stopped=%u poll_error=%u\n",name(c),unsigned(aborted),unsigned(ended));break;}
    }
    if(now.state==pcm::State::drained){ended=!interrupt&&progress&&now.left==Frames-1&&now.right==Frames-1&&now.consumed==Frames&&now.clock_us==320000&&now.delay_frames==0&&now.updates>3;
      REPORT("KODI_FFAX_DRAIN codec=%s consumed=%u left=%u right=%u clock=%u delay=%u updates=%u\n",name(c),now.consumed,now.left,now.right,static_cast<unsigned>(now.clock_us),now.delay_frames,now.updates);break;}
    last=now.consumed;OSSleepTicks(OSMillisecondsToTicks(2));
  }
  if(!ended&&!aborted)audio_abort();
  const bool closed=audio_close()&&!AXIsInit();
  REPORT("KODI_FFAX_CLOSE codec=%s closed=%u interrupt=%u\n",name(c),unsigned(closed),unsigned(interrupt));
  return good&&ended&&closed;
}
#endif
}
int main(){
#ifndef KODI_FFAX_HOST
  static_assert(sizeof(void*)==4&&__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big endian");
  WHBProcInit();const bool cafe=WHBLogCafeInit();
#endif
  av_log_set_level(AV_LOG_QUIET);
  bool pass=avcodec_version()==(60u<<16|3u<<8|100u)&&avformat_version()==(60u<<16|3u<<8|100u);
#ifdef KODI_FFAX_HOST
  DecodedAudio a;for(auto c:{Codec::aac,Codec::pcm_le,Codec::pcm_be})pass=decode(c,a)&&pass;
  REPORT("KODI_FFAX_HOST_%s\n",pass?"PASS":"FAIL");
#else
  // Abort PCM LE first, then reopen and drain all three codecs; no mocked
  // clock or test-generated sink offsets. Failure prevents subsequent starts.
  pass=pass&&play(Codec::pcm_le,true)&&play(Codec::aac,false)&&play(Codec::pcm_le,false)&&play(Codec::pcm_be,false);
  REPORT("KODI_FFAX_%s rc=%u native=1 (not physical audio or AV sync proof)\n",pass?"PASS":"FAIL",pass?0u:1u);
  if(cafe)WHBLogCafeDeinit();
  WHBProcShutdown();
#endif
  return pass?0:1;
}
