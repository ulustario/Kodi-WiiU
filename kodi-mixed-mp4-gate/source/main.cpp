// SPDX-License-Identifier: GPL-2.0-or-later
#include "mixed_decode.hpp"
#include "fixture_h264.h"
#include "fixture_mixed.hpp"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iterator>
#include <vector>
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/log.h>
}
#ifdef KODI_MIXED_NATIVE_HOST
#define REPORT std::printf
#else
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <whb/log_cafe.h>
#define REPORT OSReport
#endif
namespace {
using namespace kodiwiiu::mixed;
using kodiwiiu::audioff::Codec;
using namespace kodi_mixed_fixture;
constexpr unsigned Frames=15360,Samples=Frames*2;
template<std::size_t N>std::vector<std::uint8_t> as_vector(const std::uint8_t (&a)[N]){return {a,a+N};}
std::uint32_t fnv(const std::vector<std::uint8_t>& b){std::uint32_t h=2166136261;for(auto v:b)h=(h^v)*16777619;return h;}
std::uint32_t crc(const std::uint8_t* p,std::size_t n){
  std::uint32_t v=0xffffffff;
  for(std::size_t i=0;i<n;++i){v^=p[i];for(unsigned b=0;b<8;++b)v=(v>>1)^((v&1)?0xedb88320:0);}
  return v^0xffffffff;
}
std::int16_t sample(unsigned index){return index==2*4800?1234:index==2*12000+1?-2345:0;}
bool positive(const char* name,Codec expected,std::vector<std::uint8_t> input,std::uint32_t input_hash){
  if(fnv(input)!=input_hash)return false;
  Result a;
  if(!decode(input.data(),input.size(),a)||a.audio.codec!=expected||a.audio.rate!=48000||
     a.audio.channels!=2||a.audio.frames!=Frames||a.audio.pcm.size()!=Samples||
     a.audio.first_pts_samples!=0||a.audio.last_end_samples!=Frames||a.audio.decoded_blocks!=15||
     a.audio.packets!=(expected==Codec::aac?16u:15u)||a.video.size()!=8||a.video_packets!=8||
     a.stream_switches!=(expected==Codec::aac?16u:15u)||!a.video_drained||!a.audio_drained||!a.held_after_close||!a.released)return false;
  std::vector<std::uint8_t>().swap(input);
  for(unsigned i=0;i<8;++i){
    const auto& f=a.video[i];
    if(f.pts_us!=i*40000||f.duration_us!=40000||f.yuv.size()!=6912)return false;
    std::size_t at=0;
    for(unsigned ch=0;ch<3;++ch){
      const std::size_t n=ch?1152:4608;
      if(f.crc[ch]!=fixture_crc[i][ch]||crc(f.yuv.data()+at,n)!=fixture_crc[i][ch])return false;
      at+=n;
    }
    if(at!=f.yuv.size())return false;
    REPORT("KODI_MIXED_VIDEO codec=%s index=%u pts=%u duration=%u crc=%08x,%08x,%08x owned=1\n",
      name,i,unsigned(f.pts_us),unsigned(f.duration_us),f.crc[0],f.crc[1],f.crc[2]);
  }
  unsigned max_error=0,errors=0,different=0,peak[2]{},position[2]{},nonzero[2]{};
  std::size_t ref=0;
  for(unsigned i=0;i<Samples;++i){
    int ideal=sample(i);
    if(expected==Codec::aac){ideal=0;if(ref<std::size(aac_expected)&&aac_expected[ref].index==i)ideal=aac_expected[ref++].value;}
    int value=a.audio.pcm[i];unsigned e=unsigned(std::abs(value-ideal));
    max_error=std::max(max_error,e);different+=e!=0;errors+=e>(expected==Codec::aac?1u:0u);
    unsigned ch=i%2,mag=unsigned(std::abs(value));nonzero[ch]+=value!=0;
    if(mag>peak[ch]){peak[ch]=mag;position[ch]=i/2;}
  }
  bool peaks=expected==Codec::aac?
    (ref==std::size(aac_expected)&&peak[0]>=917&&peak[0]<=919&&peak[1]>=1751&&peak[1]<=1753):
    (peak[0]==1234&&peak[1]==2345&&nonzero[0]==1&&nonzero[1]==1);
  REPORT("KODI_MIXED_AUDIO codec=%s rate=48000 channels=2 frames=%u packets=%u blocks=%u first=0 end=15360 errors=%u max_error=%u different=%u peak=%u,%u pos=%u,%u nonzero=%u,%u owned=1\n",
    name,a.audio.frames,a.audio.packets,a.audio.decoded_blocks,errors,max_error,different,peak[0],peak[1],position[0],position[1],nonzero[0],nonzero[1]);
  REPORT("KODI_MIXED_DEMUX codec=%s formats=1 video_packets=%u audio_packets=%u switches=%u video_drain=%u audio_drain=%u held=%u released=%u\n",
    name,a.video_packets,a.audio.packets,a.stream_switches,unsigned(a.video_drained),unsigned(a.audio_drained),unsigned(a.held_after_close),unsigned(a.released));
  return errors==0&&peaks&&position[0]==4800&&position[1]==12000;
}
template<std::size_t N>bool negative(const char* name,const std::uint8_t (&bytes)[N],std::uint32_t input_hash){
  auto input=as_vector(bytes);if(fnv(input)!=input_hash)return false;
  Result a;a.video.resize(1);a.audio.pcm.push_back(1);a.released=true;
  const bool ok=!decode(input.data(),input.size(),a)&&a.video.empty()&&a.audio.pcm.empty()&&!a.released;
  REPORT("KODI_MIXED_NEGATIVE name=%s rejected=%u clear=%u\n",name,unsigned(ok),unsigned(a.video.empty()&&a.audio.pcm.empty()&&!a.released));
  return ok;
}
bool run(){
  if(avcodec_version()!=(60u<<16|3u<<8|100u)||avformat_version()!=(60u<<16|3u<<8|100u))return false;
  REPORT("KODI_MIXED_START avcodec=60.3.100 avformat=60.3.100 rate=48000 resample=0\n");
  bool ok=positive("aac",Codec::aac,as_vector(mixed_aac_mp4),mixed_aac_mp4_fnv);
  ok=positive("pcm_le",Codec::pcm_le,as_vector(mixed_pcm_le_mov),mixed_pcm_le_mov_fnv)&&ok;
  ok=positive("pcm_be",Codec::pcm_be,as_vector(mixed_pcm_be_mov),mixed_pcm_be_mov_fnv)&&ok;
  ok=negative("rate",wrong_rate_mov,wrong_rate_mov_fnv)&&ok;
  ok=negative("channels",wrong_channels_mov,wrong_channels_mov_fnv)&&ok;
  ok=negative("pts",offset_mov,offset_mov_fnv)&&ok;
  ok=negative("video_only",silent_mp4,silent_mp4_fnv)&&ok;
  ok=negative("audio_only",audio_only_m4a,audio_only_m4a_fnv)&&ok;
  ok=negative("extra_stream",three_streams_mov,three_streams_mov_fnv)&&ok;
  ok=negative("short_audio",short_audio_mov,short_audio_mov_fnv)&&ok;
  ok=negative("truncated",truncated_mp4,truncated_mp4_fnv)&&ok;
  Result a;
  const bool null=!decode(nullptr,0,a)&&!a.released;
  const bool length=!decode(mixed_aac_mp4,0,a)&&!decode(mixed_aac_mp4,16*1024*1024+1,a)&&a.video.empty()&&a.audio.pcm.empty()&&!a.released;
  REPORT("KODI_MIXED_INVALID null=%u length=%u\n",unsigned(null),unsigned(length));
  return ok&&null&&length;
}
}
int main(){
#ifndef KODI_MIXED_NATIVE_HOST
  static_assert(sizeof(void*)==4&&__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big endian");
  WHBProcInit();const bool cafe=WHBLogCafeInit();
#endif
  av_log_set_level(AV_LOG_QUIET);
  const bool ok=run();
#ifdef KODI_MIXED_NATIVE_HOST
  REPORT("KODI_MIXED_%s rc=%u native=0 (decode only; no physical AV sync)\n",ok?"PASS":"FAIL",ok?0u:1u);
#else
  REPORT("KODI_MIXED_%s rc=%u native=1 (decode only; no physical AV sync)\n",ok?"PASS":"FAIL",ok?0u:1u);
  if(cafe)WHBLogCafeDeinit();
  WHBProcShutdown();
#endif
  return ok?0:1;
}
