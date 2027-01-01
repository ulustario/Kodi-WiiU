#include "../source/pcm_clock.hpp"
#include <cassert>
#include <cstdio>
#include <vector>
using namespace kodiwiiu::pcm;
int main(){
  assert(shape(48000,2,15360)&&!shape(44100,2,15360)&&!shape(48000,1,15360)&&!shape(48000,2,0)&&!shape(48000,2,max_frames+1));
  std::vector<std::int16_t> src(30720),left(15360),right(15360);
  src[400]=1234;src[16001]=-3210;src[30000]=-1;src[30719]=32767;
  assert(planar(src.data(),left.data(),right.data(),15360));
  for(unsigned i=0;i<15360;++i){assert(left[i]==src[2*i]);assert(right[i]==src[2*i+1]);}
  assert(!planar(nullptr,left.data(),right.data(),15360)&&!planar(src.data(),left.data(),left.data(),15360));
  assert(hash(left.data(),15360)!=hash(right.data(),15360));
  Clock c{15360,144};
  assert(c.update({0,0,false,false})==State::pending&&c.time_us()==0);
  assert(c.update({0,0,true,true})==State::playing&&c.time_us()==0);
  assert(c.update({1920,1776,true,true})==State::playing&&c.samples==1776&&c.time_us()==37000);
  assert(c.update({13440,13440,true,true})==State::playing&&c.time_us()==280000&&c.delay_frames()==1920);
  assert(c.update({15359,15264,false,true})==State::playing&&c.samples==15264);
  assert(c.update({15359,15359,false,false})==State::drained&&c.samples==15360&&c.time_us()==320000&&!c.delay_frames());
  for(auto bad:{Observation{100,100,false,false},Observation{0,100,true,true},Observation{15360,15359,false,false},Observation{500,100,true,true},Observation{150,200,true,false}}){
    Clock fail{15360,144};assert(fail.update({100,100,true,true})==State::playing);
    assert(fail.update(bad)==State::error);
  }
  Clock stuck{15360,144};
  assert(stuck.update({0,0,false,false})==State::pending&&stuck.samples==0);
  assert(stuck.update({0,0,true,true})==State::playing&&stuck.samples==0);
  assert(stuck.update({0,0,false,false})==State::error);
  std::printf("KODI_WIIU_AX_PCM_HOST_PASS exact stereo copy, 320000us, early-stop/reverse/skew/invalid/absent rejected\n");
}
