#include "finite_audio.hpp"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
}
using namespace kodiwiiu::audioff;
std::vector<std::uint8_t> read(const std::string& p){
  std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};
}
int main(int argc,char** argv){
  assert(argc==2);std::string d=argv[1];
  for(auto name:{"aac.m4a","pcm.mov","pcm-be.mov"}){
    auto src=read(d+"/"+name);DecodedAudio a;
    if(!decode_audio_mp4(src.data(),src.size(),a)){std::fprintf(stderr,"decode fail %s\n",name);return 1;}
    assert(a.frames==15360&&a.rate==48000&&a.channels==2&&a.pcm.size()==30720&&a.first_pts_samples==0&&a.last_end_samples==15360);
    unsigned nonzero[2]{};int peak[2]{};unsigned pos[2]{};
    for(unsigned i=0;i<a.frames;++i)for(unsigned ch=0;ch<2;++ch){
      const auto v=a.pcm[2*i+ch];if(v)++nonzero[ch];
      const int mag=v<0?-int(v):int(v);if(mag>peak[ch]){peak[ch]=mag;pos[ch]=i;}
      if(a.codec!=Codec::aac)assert(v==(ch?(i==12000?-2345:0):(i==4800?1234:0)));
    }
    if(a.codec==Codec::aac)assert(peak[0]>500&&peak[1]>1000&&pos[0]>4750&&pos[0]<4850&&pos[1]>11950&&pos[1]<12050);
    std::printf("KODI_AUDIO_FF6_HOST %s frames=%u blocks=%u packets=%u peak=%d,%d pos=%u,%u nonzero=%u,%u\n",name,a.frames,a.decoded_blocks,a.packets,peak[0],peak[1],pos[0],pos[1],nonzero[0],nonzero[1]);
    // Source and decoder resource lifetime have ended; output remains owned.
    std::vector<std::uint8_t>().swap(src);
    const auto out=d+"/"+name+".s16le";
    std::ofstream file(out,std::ios::binary);
    for(auto v:a.pcm){const auto u=static_cast<std::uint16_t>(v);const char bytes[]={char(u&255),char(u>>8)};file.write(bytes,2);}
    assert(file.good());
  }
  for(auto name:{"wrong-rate.m4a","wrong-channels.m4a","nonzero-pts.mov"}){
    auto src=read(d+"/"+name);DecodedAudio a;assert(!decode_audio_mp4(src.data(),src.size(),a)&&a.pcm.empty());
  }
  auto aac=read(d+"/aac.m4a");DecodedAudio bad;assert(!decode_audio_mp4(nullptr,aac.size(),bad)&&bad.pcm.empty());assert(!decode_audio_mp4(aac.data(),0,bad)&&bad.pcm.empty());assert(!decode_audio_mp4(aac.data(),16*1024*1024+1,bad)&&bad.pcm.empty());assert(!decode_audio_mp4(aac.data(),aac.size()/2,bad)&&bad.pcm.empty());
  assert(avcodec_version()==(60u<<16|3u<<8|100u)); // exact FFmpeg6.0.1 libavcodec60.3.100
  std::puts("KODI_AUDIO_FF6_HOST_PASS no resampling, AAC and PCM ownership, invalid/truncated rejected");
}
