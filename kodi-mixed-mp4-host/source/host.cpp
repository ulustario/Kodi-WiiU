#include "mixed_decode.hpp"
#include "fixture_h264.h"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <string>
using namespace kodiwiiu::mixed;
using kodiwiiu::audioff::Codec;
std::vector<std::uint8_t> read(const std::string& p){
  std::ifstream f(p,std::ios::binary);assert(f);return {std::istreambuf_iterator<char>(f),{}};
}
std::vector<std::int16_t> pcm(const std::vector<std::uint8_t>& raw){
  assert(raw.size()==15360*4);std::vector<std::int16_t> v;
  for(std::size_t i=0;i<raw.size();i+=2)v.push_back(static_cast<std::int16_t>(unsigned(raw[i])|(unsigned(raw[i+1])<<8)));
  return v;
}
std::uint32_t crc(const std::uint8_t* p,std::size_t n){
  std::uint32_t v=0xffffffff;
  for(std::size_t i=0;i<n;++i){v^=p[i];for(unsigned b=0;b<8;++b)v=(v>>1)^((v&1)?0xedb88320:0);}
  return v^0xffffffff;
}
int main(int argc,char** argv){
  assert(argc==2);std::string d=argv[1];Result out;
  struct Test {const char* path;const char* expected;Codec codec;unsigned audio_packets;};
  for(auto t:{Test{"mixed-aac.mp4","aac-ref.pcm",Codec::aac,16},Test{"mixed-pcm-le.mov","input.pcm",Codec::pcm_le,15},Test{"mixed-pcm-be.mov","input.pcm",Codec::pcm_be,15}}){
    auto bytes=read(d+"/"+t.path),reference=read(d+"/"+t.expected);assert(decode(bytes.data(),bytes.size(),out));
    assert(out.audio.codec==t.codec&&out.audio.rate==48000&&out.audio.channels==2&&out.audio.frames==15360);
    assert(out.video.size()==8&&out.video_packets==8&&out.video_drained&&out.audio_drained&&out.held_after_close&&out.released);
    assert(out.stream_switches>=2&&out.audio.packets==t.audio_packets&&out.audio.decoded_blocks==15);
    auto expect=pcm(reference);assert(out.audio.pcm.size()==expect.size());
    unsigned max_error=0,different=0;
    for(std::size_t i=0;i<expect.size();++i){unsigned e=unsigned(std::abs(int(out.audio.pcm[i])-int(expect[i])));max_error=std::max(max_error,e);different+=e!=0;}
    assert(max_error<=(t.codec==Codec::aac?1u:0u));
    std::fill(bytes.begin(),bytes.end(),0); // Copie in uscita indipendenti dall'input.
    for(unsigned i=0;i<8;++i){
      const auto& f=out.video[i];assert(f.pts_us==i*40000&&f.duration_us==40000&&f.yuv.size()==6912);
      std::size_t offset=0;
      for(unsigned ch=0;ch<3;++ch){const std::size_t n=ch?1152:4608;assert(f.crc[ch]==fixture_crc[i][ch]&&crc(f.yuv.data()+offset,n)==fixture_crc[i][ch]);offset+=n;}
      assert(offset==f.yuv.size());
    }
    for(std::size_t i=0;i<expect.size();++i)assert(unsigned(std::abs(int(out.audio.pcm[i])-int(expect[i])))<=(t.codec==Codec::aac?1u:0u));
    assert(out.audio.last_end_samples==15360&&out.audio.first_pts_samples==0);
    std::printf("KODI_MIXED_PASS %s video_packets=%u audio_packets=%u blocks=%u switches=%u frames=8 yuv_bytes=55296 samples=%zu max_error=%u different=%u retained=1 released=1\n",t.path,out.video_packets,out.audio.packets,out.audio.decoded_blocks,out.stream_switches,out.audio.pcm.size(),max_error,different);
  }
  for(const char* path:{"wrong-rate.mov","wrong-channels.mov","offset.mov","silent.mp4","audio-only.m4a","three-streams.mov","short-audio.mov","truncated.mp4"}){
    auto bytes=read(d+"/"+path);assert(!decode(bytes.data(),bytes.size(),out));
    assert(out.video.empty()&&out.audio.pcm.empty()&&!out.released);
    std::printf("KODI_MIXED_REJECT %s\n",path);
  }
  assert(!decode(nullptr,0,out)&&!out.released);std::puts("KODI_MIXED_HOST_PASS one_demux=1 native48k=1 resample=0");return 0;
}
