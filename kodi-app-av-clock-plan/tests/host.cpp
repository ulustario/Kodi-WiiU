// SPDX-License-Identifier: GPL-2.0-or-later
#include "av_clock.hpp"
#include <cassert>
#include <cstdio>
using namespace kodiwiiu;
using namespace kodiwiiu::avdiag;
AudioSnapshot observation(unsigned n,pcm::State state=pcm::State::playing){
 unsigned offset=n==Frames?Frames-1:n;
 return {state,Frames,offset,offset,n,n/144+1,n/144,144,std::uint64_t(n)*1000000/Rate,Frames-n};
}
int main(){
 Timeline t;
 assert(t.before(observation(0,pcm::State::pending),0,0,40000)==Decision::Due);
 assert(t.after(observation(144)));
 for(unsigned i=1;i<VideoFrames;++i){
   assert(t.before(observation(i*FrameSamples-48),i,i*40000,40000)==Decision::Wait);
   assert(t.before(observation(i*FrameSamples+48),i,i*40000,40000)==Decision::Due);
   assert(t.after(observation(i*FrameSamples+576)));
 }
 assert(t.complete(observation(Frames,pcm::State::drained)));
 Timeline late;assert(late.before(observation(1920),0,0,40000)==Decision::Late);
 Timeline after;assert(after.before(observation(0),0,0,40000)==Decision::Due);assert(!after.after(observation(1920)));
 Timeline invalid;auto s=observation(144);s.clock_us=3001;assert(invalid.before(s,0,0,40000)==Decision::Fault);
 Timeline backward;assert(backward.before(observation(144),0,0,40000)==Decision::Due);assert(!backward.after(observation(0)));
 Timeline incorrect;assert(incorrect.before(observation(0),0,1,40000)==Decision::Fault);
 Timeline incomplete;assert(!incomplete.complete(observation(Frames,pcm::State::drained)));
 Timeline skew;auto q=observation(144);q.right=433;assert(skew.before(q,0,0,40000)==Decision::Fault);
 Timeline delay;auto d=observation(144);d.delay_frames=0;assert(delay.before(d,0,0,40000)==Decision::Fault);
 std::puts("KODI_AVDIAG_TIMELINE_HOST_TEST_PASS (arithmetic only, not runtime sync proof)");
}
