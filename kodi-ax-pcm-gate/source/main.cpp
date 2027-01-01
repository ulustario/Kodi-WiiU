#include "ax_pcm.hpp"
#include <coreinit/debug.h>
#include <coreinit/time.h>
#include <coreinit/thread.h>
#include <proc_ui/procui.h>
#include <whb/proc.h>
#include <whb/log.h>
#include <whb/log_cafe.h>
#include <vector>
#include <cstdio>
using namespace kodiwiiu;
int main(){
  WHBProcInit();
  const bool log=WHBLogCafeInit();
  constexpr unsigned frames=48000;
  static_assert(std::uint64_t(pcm::max_frames)*1000000/pcm::rate<=std::numeric_limits<unsigned>::max());
  std::vector<std::int16_t> data(2*frames);
  // Impulsi isolati a bassissima ampiezza: non sono musica né un campione.
  data[2*4800]=1234;data[2*12000+1]=-2345;
  bool started=false,drained=false,aborted=false,failed=false,reported=false;
  unsigned last=0;
  OSTime started_at=0;
  const OSTime boot=OSGetTime();
  while(WHBProcIsRunning()){
    if(OSTicksToMilliseconds(OSGetTime()-boot)>12000){failed=true;WHBProcStopRunning();continue;}
    if(!ProcUIInForeground()){
      if(started){aborted=audio_abort();failed=true;WHBProcStopRunning();}
      OSSleepTicks(OSMillisecondsToTicks(10));continue;
    }
    if(!started){
      if(!audio_start(data.data(),frames)){failed=true;WHBProcStopRunning();continue;}
      started=true;started_at=OSGetTime();
      // Prove ownership by destroying the source data after the copy.
      std::vector<std::int16_t>().swap(data);
    }
    const auto now=audio_poll();
    if(now.state==pcm::State::error||now.consumed<last){failed=true;WHBProcStopRunning();continue;}
    if(!reported&&now.consumed>0&&now.callback_count>0){
      OSReport("KODI_WIIU_AX_PCM_PROGRESS consumed=%u left=%u right=%u callbacks=%u clock_us=%u delay=%u\n",
       now.consumed,now.left,now.right,now.callback_count,static_cast<unsigned>(now.clock_us),now.delay_frames);
      reported=true;
    }
    if(now.state==pcm::State::drained){
      drained=now.left==frames-1&&now.right==frames-1&&now.consumed==frames&&now.clock_us==1000000&&!now.delay_frames&&now.updates>3&&now.callback_count>0&&reported;
      OSReport("KODI_WIIU_AX_PCM_DRAIN frames=%u consumed=%u left=%u right=%u callbacks=%u updates=%u clock_us=%u delay=%u\n",
       frames,now.consumed,now.left,now.right,now.callback_count,now.updates,static_cast<unsigned>(now.clock_us),now.delay_frames);
      WHBProcStopRunning();
    }else if(OSTicksToMilliseconds(OSGetTime()-started_at)>8000){
      failed=true;aborted=audio_abort();WHBProcStopRunning();
    }
    last=now.consumed;
    OSSleepTicks(OSMillisecondsToTicks(2));
  }
  const bool closed=audio_close();
  OSReport("KODI_WIIU_AX_PCM_CLEANUP closed=%u aborted=%u drained=%u\n",unsigned(closed),unsigned(aborted),unsigned(drained));
  const int rc=started&&drained&&closed&&!aborted&&!failed?0:1;
  OSReport("KODI_WIIU_AX_PCM_%s rc=%d (not physical audio or Kodi AE proof)\n",rc?"FAIL":"PASS",rc);
  if(log)WHBLogCafeDeinit();
  WHBProcShutdown();
  return rc;
}
