#pragma once
#include <cstddef>
#include <cstdint>
#include <limits>
namespace kodiwiiu::pcm {
constexpr unsigned rate=48000, max_frames=rate*10;
constexpr bool shape(unsigned sample_rate,unsigned channels,unsigned frames) {
  return sample_rate==rate&&channels==2&&frames>0&&frames<=max_frames;
}
inline bool planar(const std::int16_t* src,std::int16_t* left,std::int16_t* right,unsigned frames) {
  if(!src||!left||!right||left==right||!shape(rate,2,frames))return false;
  for(unsigned i=0;i<frames;++i){left[i]=src[i*2];right[i]=src[i*2+1];}
  return true;
}
// Hash byte canonico BE, indipendente dall'endian host, nessuna elaborazione audio.
inline std::uint32_t hash(const std::int16_t* p,unsigned frames) {
  std::uint32_t h=2166136261u;
  for(unsigned i=0;i<frames;++i){auto s=static_cast<std::uint16_t>(p[i]);h=(h^(s>>8))*16777619u;h=(h^(s&255))*16777619u;}
  return h;
}
enum class State { pending,playing,drained,error };
struct Observation { unsigned left,right; bool left_running,right_running; };
struct Clock {
  unsigned total{},quantum{},left{},right{},samples{},updates{};
  bool seen_running{};
  State state{State::pending};
  // Offset is the next sample while running; inclusive final sample after stop.
  // Never synthesize progress from wall time, callback count or submission size.
  State update(Observation o) {
    if(state==State::error||state==State::drained)return state;
    if(!shape(rate,2,total)||!quantum||o.left>=total||o.right>=total||
       o.left<left||o.right<right||
       (o.left>o.right?o.left-o.right:o.right-o.left)>2*quantum)
      return state=State::error;
    if(o.left>left||o.right>right)++updates;
    left=o.left;right=o.right;
    seen_running|=o.left_running||o.right_running;
    if(!o.left_running&&!o.right_running){
      if(seen_running&&updates>0&&left==total-1&&right==total-1){
        samples=total;return state=State::drained;
      }
      if(seen_running||left||right)return state=State::error;
      return state=State::pending;
    }
    // A channel may finish within a quantum of its peer, not early.
    if((!o.left_running&&left!=total-1)||(!o.right_running&&right!=total-1))
      return state=State::error;
    samples=left<right?left:right;
    return state=State::playing;
  }
  std::uint64_t time_us() const { return static_cast<std::uint64_t>(samples)*1000000/rate; }
  unsigned delay_frames() const {return total>=samples?total-samples:0;}
};
}
