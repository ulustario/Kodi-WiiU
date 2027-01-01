// SPDX-License-Identifier: GPL-2.0-or-later
#include "mixed_decode.hpp"
#include "fixture_h264.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <cerrno>
#include <limits>
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/channel_layout.h>
#include <libavutil/mathematics.h>
#include <libavutil/mem.h>
#include <libavutil/samplefmt.h>
}
namespace kodiwiiu::mixed {
namespace {
using audioff::DecodedAudio;
using audioff::Codec;
constexpr unsigned Rate=48000,Channels=2,MaxFrames=15360;
constexpr std::size_t MaxBytes=16*1024*1024;
constexpr unsigned MaxPackets=65536;
constexpr int W=FIXTURE_WIDTH,H=FIXTURE_HEIGHT;
constexpr std::int64_t FrameUs=40000;
#include "audio_io.inc"
#include "audio_append.inc"
struct Resources {
  AVIOContext* io{};AVFormatContext* format{};
  AVCodecContext* video{},*audio{};AVPacket* packet{};
  AVFrame* work{},*held{};
  ~Resources(){close();av_frame_free(&held);}
  void close(){
    av_frame_free(&work);av_packet_free(&packet);
    avcodec_free_context(&video);avcodec_free_context(&audio);
    if(format)avformat_close_input(&format);
    if(io){av_freep(&io->buffer);avio_context_free(&io);}
  }
  bool closed()const{return !io&&!format&&!video&&!audio&&!packet&&!work;}
};
std::uint32_t crc32(const std::uint8_t* p,int stride,int w,int h){
  std::uint32_t v=UINT32_C(0xffffffff);
  for(int y=0;y<h;++y){for(int x=0;x<w;++x){v^=p[x];for(unsigned b=0;b<8;++b)v=(v>>1)^((v&1)?UINT32_C(0xedb88320):0);}p+=stride;}
  return v^UINT32_C(0xffffffff);
}
bool valid_picture(const AVFrame& f,unsigned n){
  if(n>=FIXTURE_FRAMES||f.width!=W||f.height!=H||f.format!=AV_PIX_FMT_YUV420P||
      !f.buf[0]||(f.flags&AV_FRAME_FLAG_CORRUPT)||f.decode_error_flags||
      f.best_effort_timestamp!=n*FrameUs||f.pts!=n*FrameUs||f.duration!=FrameUs)return false;
  for(unsigned i=0;i<3;++i){
    const int w=i?W/2:W,h=i?H/2:H;
    if(!f.data[i]||f.linesize[i]<w||crc32(f.data[i],f.linesize[i],w,h)!=fixture_crc[n][i])return false;
  }
  return true;
}
bool video_append(Resources& r,Result& out){
  const unsigned n=out.video.size();const AVFrame& f=*r.work;
  if(!valid_picture(f,n))return false;
  if(!n&&av_frame_ref(r.held,&f)<0)return false;
  VideoFrame v;v.pts_us=f.pts;v.duration_us=f.duration;
  v.yuv.reserve(W*H*3/2);
  for(unsigned i=0;i<3;++i){
    const int w=i?W/2:W,h=i?H/2:H;
    v.crc[i]=fixture_crc[n][i];
    for(int y=0;y<h;++y){const auto* p=f.data[i]+y*f.linesize[i];v.yuv.insert(v.yuv.end(),p,p+w);}
  }
  if(v.yuv.size()!=W*H*3/2)return false;
  out.video.push_back(std::move(v));return true;
}
bool receive(Resources& r,AVCodecContext* context,AVRational tb,Result& out,bool draining,bool video){
  for(;;){
    const int rc=avcodec_receive_frame(context,r.work);
    if(rc==AVERROR(EAGAIN))return !draining;
    if(rc==AVERROR_EOF){if(draining){if(video)out.video_drained=true;else out.audio_drained=true;}return draining;}
    if(rc<0)return false;
    const bool ok=video?video_append(r,out):append(*r.work,tb,out.audio);
    av_frame_unref(r.work);if(!ok)return false;
  }
}
bool open_decoder(AVCodecContext*& context,const AVCodecParameters* par,AVRational tb){
  const AVCodec* decoder=avcodec_find_decoder(par->codec_id);
  if(!decoder)return false;
  context=avcodec_alloc_context3(decoder);
  if(!context||avcodec_parameters_to_context(context,par)<0)return false;
  context->pkt_timebase=tb;context->thread_count=1;context->err_recognition=AV_EF_EXPLODE;
  return avcodec_open2(context,decoder,nullptr)==0;
}
bool decode_impl(Input& in,Result& out){
  Resources r;
  auto* buffer=static_cast<std::uint8_t*>(av_malloc(4096));if(!buffer)return false;
  r.io=avio_alloc_context(buffer,4096,0,&in,read_bytes,nullptr,seek_bytes);
  if(!r.io){av_free(buffer);return false;}
  r.format=avformat_alloc_context();if(!r.format)return false;
  r.format->pb=r.io;r.format->flags|=AVFMT_FLAG_CUSTOM_IO;r.format->io_open=deny_external_io;
  r.format->probesize=std::min<std::size_t>(in.size,MaxBytes);r.format->max_analyze_duration=1000000;
  auto* mov=av_find_input_format("mov");if(!mov)return false;
  if(avformat_open_input(&r.format,nullptr,mov,nullptr)<0||avformat_find_stream_info(r.format,nullptr)<0||r.format->nb_streams!=2)return false;
  int vi=-1,ai=-1;
  for(unsigned i=0;i<r.format->nb_streams;++i){
    const auto* p=r.format->streams[i]->codecpar;if(!p)return false;
    if(p->codec_type==AVMEDIA_TYPE_VIDEO&&vi<0)vi=i;
    else if(p->codec_type==AVMEDIA_TYPE_AUDIO&&ai<0)ai=i;
    else return false;
  }
  if(vi<0||ai<0)return false;
  const AVStream* vs=r.format->streams[vi],*as=r.format->streams[ai];
  const AVCodecParameters* vp=vs->codecpar,*ap=as->codecpar;
  if(vp->codec_id!=AV_CODEC_ID_H264||vp->width!=W||vp->height!=H||
      vs->time_base.num!=1||vs->time_base.den!=90000||vs->start_time!=0||
      vs->duration!=28800||vs->nb_frames!=FIXTURE_FRAMES||
      ap->sample_rate!=Rate||!stereo(ap->ch_layout)||as->time_base.num!=1||as->time_base.den!=Rate||
      as->start_time!=0||as->duration!=MaxFrames)return false;
  switch(ap->codec_id){
    case AV_CODEC_ID_AAC:out.audio.codec=Codec::aac;break;
    case AV_CODEC_ID_PCM_S16LE:out.audio.codec=Codec::pcm_le;break;
    case AV_CODEC_ID_PCM_S16BE:out.audio.codec=Codec::pcm_be;break;
    default:return false;
  }
  const AVRational us{1,AV_TIME_BASE},audio_tb=as->time_base;
  if(!open_decoder(r.video,vp,us)||!open_decoder(r.audio,ap,audio_tb))return false;
  r.packet=av_packet_alloc();r.work=av_frame_alloc();r.held=av_frame_alloc();
  if(!r.packet||!r.work||!r.held)return false;
  out.audio.rate=Rate;out.audio.channels=Channels;out.audio.pcm.reserve(MaxFrames*2);
  int rc,last=-1;unsigned packets=0;
  // Unico ciclo demux: instradamento per indice reale della traccia, non due input.
  while((rc=av_read_frame(r.format,r.packet))>=0){
    const int stream=r.packet->stream_index;
    if((stream!=vi&&stream!=ai)||r.packet->size<=0||(r.packet->flags&AV_PKT_FLAG_CORRUPT)||packets++>=MaxPackets)return false;
    if(last>=0&&last!=stream)++out.stream_switches;
    last=stream;
    bool video=stream==vi;auto* context=video?r.video:r.audio;
    if(video){
      av_packet_rescale_ts(r.packet,vs->time_base,us);
      const auto pts=out.video_packets*FrameUs;
      if(r.packet->pts!=pts||r.packet->dts!=pts||r.packet->duration!=FrameUs||out.video_packets>=FIXTURE_FRAMES)return false;
      ++out.video_packets;
    }else ++out.audio.packets;
    const int sent=avcodec_send_packet(context,r.packet);av_packet_unref(r.packet);
    if(sent<0||!receive(r,context,video?us:audio_tb,out,false,video))return false;
  }
  if(rc!=AVERROR_EOF||r.io->error<0||out.stream_switches<2||out.video_packets!=FIXTURE_FRAMES||!out.audio.packets)return false;
  if(avcodec_send_packet(r.video,nullptr)<0||!receive(r,r.video,us,out,true,true)||
     avcodec_send_packet(r.audio,nullptr)<0||!receive(r,r.audio,audio_tb,out,true,false))return false;
  if(!out.video_drained||!out.audio_drained||out.video.size()!=FIXTURE_FRAMES||
     out.audio.frames!=MaxFrames||out.audio.pcm.size()!=MaxFrames*2||out.audio.first_pts_samples!=0||out.audio.last_end_samples!=MaxFrames||
     out.video.front().pts_us!=0||out.video.back().pts_us+out.video.back().duration_us!=320000)return false;
  r.close();out.held_after_close=r.closed()&&valid_picture(*r.held,0);
  av_frame_unref(r.held);out.released=r.closed()&&!r.held->buf[0]&&!r.held->data[0];
  return out.held_after_close&&out.released;
}
}
bool decode(const std::uint8_t* bytes,std::size_t size,Result& out){
  out={};if(!bytes||size<32||size>MaxBytes)return false;
  Input in{bytes,size,0};Result candidate;
  if(!decode_impl(in,candidate))return false;
  out=std::move(candidate);return true;
}
}
