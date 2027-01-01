// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "ax_pcm.hpp"
#include <cstdint>
namespace kodiwiiu::avdiag {
// Solo osservazioni AX effettive. Non produce audio, non usa il tempo host.
constexpr unsigned Frames=15360,Rate=48000,VideoFrames=8,FrameSamples=1920;
constexpr unsigned FrameUs=40000;
enum class Decision { Wait,Due,Late,Fault };
struct Timeline {
  unsigned presented{},last{},began{},quantum{};
  bool active{},submission{},fault{},drained{};
  bool observe(const AudioSnapshot& s){
    if(fault||drained||s.frames!=Frames||!s.quantum||s.quantum>1024||
       (quantum&&s.quantum!=quantum)||s.consumed>Frames||s.consumed<last||
       s.left>=Frames||s.right>=Frames||
       (s.left>s.right?s.left-s.right:s.right-s.left)>2*s.quantum||
       s.delay_frames!=Frames-s.consumed||s.clock_us!=std::uint64_t(s.consumed)*1000000/Rate||
       s.state==pcm::State::error){fault=true;return false;}
    if(s.state==pcm::State::pending){if(active||s.left||s.right||s.consumed){fault=true;return false;}}
    else if(s.state==pcm::State::playing){
      if(s.consumed!=(s.left<s.right?s.left:s.right)){fault=true;return false;}
      active=true;
    }else if(s.state==pcm::State::drained){
      if(!active||s.left!=Frames-1||s.right!=Frames-1||s.consumed!=Frames||!s.updates||!s.callback_count){fault=true;return false;}
      drained=true;
    }else{fault=true;return false;}
    quantum=s.quantum;last=s.consumed;return true;
  }
  Decision before(const AudioSnapshot& s,unsigned index,std::int64_t pts,std::int64_t duration){
    if(submission||index!=presented||index>=VideoFrames||pts!=std::int64_t(index)*FrameUs||duration!=FrameUs||!observe(s)){
      fault=true;return Decision::Fault;}
    if(drained||s.consumed>=(index+1)*FrameSamples){fault=true;return Decision::Late;}
    if(s.consumed<index*FrameSamples)return Decision::Wait;
    // Frame zero may be submitted while AX is pending at actual offset 0.
    // Later frames require observed playing state, never a wall-clock fallback.
    if(index&&(!active||s.state!=pcm::State::playing)){fault=true;return Decision::Fault;}
    began=s.consumed;submission=true;return Decision::Due;
  }
  bool after(const AudioSnapshot& s){
    if(!submission||!observe(s)||drained||s.consumed<began||s.consumed>=(presented+1)*FrameSamples){fault=true;return false;}
    submission=false;++presented;return true;
  }
  bool complete(const AudioSnapshot& s){
    if(submission||presented!=VideoFrames||!observe(s))return false;
    return drained&&!fault&&last==Frames;
  }
};
}
