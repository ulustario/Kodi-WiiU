#include "original_bridge.hpp"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include "fixture_mixed.hpp"
#include <cassert>
#include <cstdio>
#include <iterator>
#include <vector>
extern "C" { 
#include <libavutil/log.h>
}
using namespace kodiwiiu::mixed;
using namespace kodi_mixed_fixture;
using kodiwiiu::audioff::Codec;
template<std::size_t N>void positive(const char* label,const std::uint8_t (&input)[N],Codec codec){
 OriginalBridge bridge;Result out;
 assert(decode_with_original_bridge(input,N,out,bridge));
 const auto s=bridge.stats();const unsigned n=codec==Codec::aac?16:15;
 assert(s.packets==8+n&&s.video_packets==8&&s.audio_packets==n&&s.padding==s.packets&&s.pictures==8&&s.reused==6&&s.held&&s.released);
 assert(s.skip_samples==(codec==Codec::aac?1024u:0u)&&s.side_packets==(codec==Codec::aac?1u:0u));
 unsigned errors=0,max_error=0,ref=0;
 for(unsigned i=0;i<out.audio.pcm.size();++i){
  int ideal=i==9600?1234:i==24001?-2345:0;
  if(codec==Codec::aac){ideal=0;if(ref<std::size(aac_expected)&&aac_expected[ref].index==i)ideal=aac_expected[ref++].value;}
  auto e=unsigned(std::abs(int(out.audio.pcm[i])-ideal));max_error=std::max(max_error,e);errors+=e>(codec==Codec::aac?1u:0u);
 }
 assert(!errors&&out.video.size()==8&&out.audio.frames==15360&&out.held_after_close&&out.released);
 std::printf("KODI_MIXED_ORIGINAL_PASS codec=%s packets=%u side=%u skip=%u padding=%u pictures=%u reused=%u held=1 released=1 max_error=%u\n",label,s.packets,s.side_packets,s.skip_samples,s.padding,s.pictures,s.reused,max_error);
}
template<std::size_t N>void negative(const char* label,const std::uint8_t (&input)[N]){
 OriginalBridge bridge;Result out;out.video.resize(1);out.audio.pcm.push_back(1);out.released=true;
 assert(!decode_with_original_bridge(input,N,out,bridge));
 assert(out.video.empty()&&out.audio.pcm.empty()&&!out.released&&!bridge.stats().released);
 std::printf("KODI_MIXED_ORIGINAL_REJECT name=%s clear=1\n",label);
}
int main(){
 CServiceBroker::CreateLogging();av_log_set_level(AV_LOG_QUIET);
 assert(avcodec_version()==(60u<<16|3u<<8|100u)&&avformat_version()==(60u<<16|3u<<8|100u));
 positive("aac",mixed_aac_mp4,Codec::aac);positive("pcm_le",mixed_pcm_le_mov,Codec::pcm_le);positive("pcm_be",mixed_pcm_be_mov,Codec::pcm_be);
 negative("rate",wrong_rate_mov);negative("channels",wrong_channels_mov);negative("offset",offset_mov);negative("video_only",silent_mp4);negative("audio_only",audio_only_m4a);negative("extra_stream",three_streams_mov);negative("short_audio",short_audio_mov);negative("truncated",truncated_mp4);
 {OriginalBridge bridge;Result out;assert(!decode_with_original_bridge(nullptr,0,out,bridge)&&out.video.empty()&&out.audio.pcm.empty());}
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 std::puts("KODI_MIXED_ORIGINAL_HOST_PASS (DemuxUtils and Picture bodies, no full demux/player ABI)");
}
