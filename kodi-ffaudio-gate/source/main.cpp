// SPDX-License-Identifier: GPL-2.0-or-later
#include "finite_audio.hpp"
#include "fixture_audio.hpp"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iterator>
#include <utility>
#include <vector>
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/log.h>
}
#ifdef KODI_FFAUDIO_HOST
#define REPORT std::printf
#else
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <whb/log_cafe.h>
#define REPORT OSReport
#endif
namespace {
using namespace kodiwiiu::audioff;
using namespace kodi_ffaudio_fixture;
constexpr unsigned Frames=15360,Samples=Frames*2;
template<std::size_t N> std::vector<std::uint8_t> as_vector(const std::uint8_t (&a)[N]){return {a,a+N};}
std::int16_t sample(unsigned index){return index==2*4800?1234:index==2*12000+1?-2345:0;}
void append_pcm(std::vector<std::uint8_t>& data,bool be){
  data.reserve(data.size()+Samples*2);
  for(unsigned i=0;i<Samples;++i){
    const auto v=static_cast<std::uint16_t>(sample(i));
    data.push_back(static_cast<std::uint8_t>(be?v>>8:v&255));
    data.push_back(static_cast<std::uint8_t>(be?v&255:v>>8));
  }
}
std::uint32_t hash(const std::vector<std::uint8_t>& bytes){
  std::uint32_t h=2166136261u;for(auto b:bytes)h=(h^b)*16777619u;return h;
}
bool positive(const char* name,Codec expected,std::vector<std::uint8_t> input,std::uint32_t input_hash){
  if(hash(input)!=input_hash)return false;
  DecodedAudio a;
  if(!decode_audio_mp4(input.data(),input.size(),a)||a.codec!=expected||a.rate!=48000||
     a.channels!=2||a.frames!=Frames||a.pcm.size()!=Samples||a.first_pts_samples!=0||
     a.last_end_samples!=Frames||a.decoded_blocks!=15||a.packets!=(expected==Codec::aac?16u:15u))return false;
  // All original container bytes, AVFrame/packet/context and AVIO are gone
  // before the independent numeric comparison, proving output ownership.
  std::vector<std::uint8_t>().swap(input);
  unsigned max_error=0,errors=0,different=0,nonzero[2]{},peak[2]{},position[2]{};
  std::size_t ref=0;
  for(unsigned i=0;i<Samples;++i){
    int expected_value=0;
    if(expected==Codec::aac){
      if(ref<std::size(aac_expected)&&aac_expected[ref].index==i)expected_value=aac_expected[ref++].value;
    }else expected_value=sample(i);
    const int value=a.pcm[i];const unsigned error=unsigned(std::abs(value-expected_value));
    max_error=std::max(max_error,error);different+=error!=0;
    errors+=error>(expected==Codec::aac?1u:0u);
    const unsigned ch=i%2,mag=unsigned(std::abs(value));
    nonzero[ch]+=value!=0;if(mag>peak[ch]){peak[ch]=mag;position[ch]=i/2;}
  }
  const bool peaks=expected==Codec::aac?
    (ref==std::size(aac_expected)&&peak[0]>=917&&peak[0]<=919&&peak[1]>=1751&&peak[1]<=1753):
    (peak[0]==1234&&peak[1]==2345&&nonzero[0]==1&&nonzero[1]==1);
  const bool valid=errors==0&&peaks&&position[0]==4800&&position[1]==12000;
  REPORT("KODI_FFAUDIO_DECODE codec=%s rate=48000 channels=2 frames=%u packets=%u blocks=%u first=0 end=15360 owned=1 errors=%u max_error=%u different=%u peak=%u,%u pos=%u,%u nonzero=%u,%u\n",
    name,a.frames,a.packets,a.decoded_blocks,errors,max_error,different,peak[0],peak[1],position[0],position[1],nonzero[0],nonzero[1]);
  return valid;
}
bool negative(std::vector<std::uint8_t> input,std::uint32_t input_hash){
  if(hash(input)!=input_hash)return false;
  DecodedAudio a;a.frames=8;a.pcm.push_back(1);
  return !decode_audio_mp4(input.data(),input.size(),a)&&a.codec==Codec::none&&a.frames==0&&a.pcm.empty();
}
bool run(){
  if(avcodec_version()!=(60u<<16|3u<<8|100u)||avformat_version()!=(60u<<16|3u<<8|100u))return false;
  REPORT("KODI_FFAUDIO_START avcodec=60.3.100 avformat=60.3.100 resample=0\n");
  auto le=as_vector(pcm_le_prefix);append_pcm(le,false);
  auto be=as_vector(pcm_be_prefix);append_pcm(be,true);
  bool ok=positive("aac",Codec::aac,as_vector(aac),aac_m4a_fnv);
  const bool good_le=positive("pcm_le",Codec::pcm_le,std::move(le),pcm_mov_fnv);
  const bool good_be=positive("pcm_be",Codec::pcm_be,std::move(be),pcm_be_mov_fnv);ok=ok&&good_le&&good_be;
  bool wrongRate=negative(as_vector(wrong_rate),wrong_rate_m4a_fnv);
  bool wrongChannels=negative(as_vector(wrong_channels),wrong_channels_m4a_fnv);
  auto shifted=as_vector(nonzero_pts_prefix);append_pcm(shifted,false);
  shifted.insert(shifted.end(),nonzero_pts_suffix,nonzero_pts_suffix+std::size(nonzero_pts_suffix));
  bool wrongPts=negative(std::move(shifted),nonzero_pts_mov_fnv);
  DecodedAudio a;
  bool trunc=!decode_audio_mp4(aac,std::size(aac)/2,a)&&a.pcm.empty();
  bool pointer=!decode_audio_mp4(nullptr,std::size(aac),a)&&a.pcm.empty();
  bool length=!decode_audio_mp4(aac,0,a)&&!decode_audio_mp4(aac,16*1024*1024+1,a)&&a.pcm.empty();
  REPORT("KODI_FFAUDIO_NEGATIVE rate=%u channels=%u pts=%u trunc=%u null=%u length=%u\n",unsigned(wrongRate),unsigned(wrongChannels),unsigned(wrongPts),unsigned(trunc),unsigned(pointer),unsigned(length));
  return ok&&wrongRate&&wrongChannels&&wrongPts&&trunc&&pointer&&length;
}
}
int main(){
#ifndef KODI_FFAUDIO_HOST
  static_assert(sizeof(void*)==4&&__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big endian");
  WHBProcInit();const bool cafe=WHBLogCafeInit();
#endif
  // Expected malformed input is checked by explicit return and zero output;
  // no stderr-dependent assertion or warning-based success.
  av_log_set_level(AV_LOG_QUIET);
  const bool ok=run();
#ifdef KODI_FFAUDIO_HOST
  REPORT("KODI_FFAUDIO_%s rc=%u native=0 (no physical audio or AV sync proof)\n",ok?"PASS":"FAIL",ok?0u:1u);
#else
  REPORT("KODI_FFAUDIO_%s rc=%u native=1 (no physical audio or AV sync proof)\n",ok?"PASS":"FAIL",ok?0u:1u);
  if(cafe)WHBLogCafeDeinit();
  WHBProcShutdown();
#endif
  return ok?0:1;
}
