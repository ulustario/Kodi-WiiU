#include "finite_audio.hpp"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <cerrno>
#include <limits>
#include <memory>
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/channel_layout.h>
#include <libavutil/mathematics.h>
#include <libavutil/mem.h>
#include <libavutil/samplefmt.h>
}
namespace kodiwiiu::audioff {
namespace {
constexpr unsigned Rate=48000,Channels=2,MaxFrames=Rate*10;
constexpr std::size_t MaxBytes=16*1024*1024;
constexpr unsigned MaxPackets=65536;
struct Input {const std::uint8_t* data;std::size_t size,pos;};
int read_bytes(void* opaque,std::uint8_t* dst,int requested){
  auto& in=*static_cast<Input*>(opaque);
  if(!dst||requested<=0||in.pos>in.size)return AVERROR(EINVAL);
  if(in.pos==in.size)return AVERROR_EOF;
  const auto n=std::min<std::size_t>(requested,in.size-in.pos);
  std::memcpy(dst,in.data+in.pos,n);in.pos+=n;return static_cast<int>(n);
}
int64_t seek_bytes(void* opaque,std::int64_t off,int whence){
  auto& in=*static_cast<Input*>(opaque);whence&=~AVSEEK_FORCE;
  if(whence==AVSEEK_SIZE)return in.size;
  std::int64_t base=whence==SEEK_SET?0:whence==SEEK_CUR?std::int64_t(in.pos):whence==SEEK_END?std::int64_t(in.size):-1;
  if(base<0||off<-base||off>std::int64_t(in.size)-base)return AVERROR(EINVAL);
  in.pos=static_cast<std::size_t>(base+off);return in.pos;
}
int deny_external_io(AVFormatContext*,AVIOContext**,const char*,int,AVDictionary**){return AVERROR(EPERM);}
struct Resources {
  AVIOContext* io{};AVFormatContext* format{};AVCodecContext* codec{};AVPacket* packet{};AVFrame* frame{};
  ~Resources(){
    av_frame_free(&frame);av_packet_free(&packet);avcodec_free_context(&codec);
    if(format)avformat_close_input(&format);
    if(io){av_freep(&io->buffer);avio_context_free(&io);}
  }
};
bool stereo(const AVChannelLayout& layout){
  AVChannelLayout expected{};expected.order=AV_CHANNEL_ORDER_NATIVE;expected.nb_channels=2;expected.u.mask=AV_CH_LAYOUT_STEREO;
  return av_channel_layout_check(&layout)&&av_channel_layout_compare(&layout,&expected)==0;
}
std::int16_t convert(float sample,bool& valid){
  if(!std::isfinite(sample)){valid=false;return 0;}
  if(sample<=-1.0f)return -32768;
  if(sample>=32767.0f/32768.0f)return 32767;
  return static_cast<std::int16_t>(std::lround(double(sample)*32768.0));
}
bool append(const AVFrame& f,const AVRational tb,DecodedAudio& out){
  if(f.sample_rate!=Rate||!stereo(f.ch_layout)||f.nb_samples<=0||unsigned(f.nb_samples)>MaxFrames-out.frames||
     (f.flags&AV_FRAME_FLAG_CORRUPT)||f.decode_error_flags||
     f.best_effort_timestamp==AV_NOPTS_VALUE||!f.extended_data)return false;
  const auto sample=av_rescale_q(f.best_effort_timestamp,tb,AVRational{1,Rate});
  // Every block must start exactly where the previous block ended. FFmpeg
  // automatically consumes AAC priming skip-samples unless SKIP_MANUAL set.
  if(sample!=out.frames)return false;
  if(!out.frames)out.first_pts_samples=sample;
  const auto length=unsigned(f.nb_samples);
  const auto before=out.pcm.size();out.pcm.resize(before+2*length);
  auto* dst=out.pcm.data()+before;
  if(f.format==AV_SAMPLE_FMT_S16){
    if(!f.extended_data[0]||f.linesize[0]<int(length*2*sizeof(std::int16_t)))return false;
    std::memcpy(dst,f.extended_data[0],length*2*sizeof(std::int16_t));
  }else if(f.format==AV_SAMPLE_FMT_S16P){
    if(!f.extended_data[0]||!f.extended_data[1]||f.linesize[0]<int(length*sizeof(std::int16_t)))return false;
    for(unsigned i=0;i<length;++i)for(unsigned ch=0;ch<2;++ch)
      std::memcpy(dst+2*i+ch,f.extended_data[ch]+i*sizeof(std::int16_t),sizeof(std::int16_t));
  }else if(f.format==AV_SAMPLE_FMT_FLTP){
    if(!f.extended_data[0]||!f.extended_data[1]||f.linesize[0]<int(length*sizeof(float)))return false;
    bool valid=true;
    for(unsigned i=0;i<length;++i)for(unsigned ch=0;ch<2;++ch){
      float v;std::memcpy(&v,f.extended_data[ch]+i*sizeof(float),sizeof v);
      dst[2*i+ch]=convert(v,valid);
    }
    if(!valid)return false;
  }else return false;
  out.frames+=length;out.last_end_samples=sample+length;++out.decoded_blocks;return true;
}
bool receive(Resources& r,const AVRational tb,DecodedAudio& out,bool draining){
  for(;;){
    const int rc=avcodec_receive_frame(r.codec,r.frame);
    if(rc==AVERROR(EAGAIN))return !draining;
    if(rc==AVERROR_EOF)return draining;
    if(rc<0)return false;
    const bool ok=append(*r.frame,tb,out);
    av_frame_unref(r.frame);if(!ok)return false;
  }
}
bool decode(Input& in,DecodedAudio& out){
  Resources r;
  auto* buffer=static_cast<std::uint8_t*>(av_malloc(4096));if(!buffer)return false;
  r.io=avio_alloc_context(buffer,4096,0,&in,read_bytes,nullptr,seek_bytes);
  if(!r.io){av_free(buffer);return false;}
  r.format=avformat_alloc_context();if(!r.format)return false;
  r.format->pb=r.io;r.format->flags|=AVFMT_FLAG_CUSTOM_IO;r.format->io_open=deny_external_io;
  r.format->probesize=std::min<std::size_t>(in.size,MaxBytes);
  r.format->max_analyze_duration=1000000;
  auto* mov=av_find_input_format("mov");if(!mov)return false;
  if(avformat_open_input(&r.format,nullptr,mov,nullptr)<0||avformat_find_stream_info(r.format,nullptr)<0||r.format->nb_streams!=1)return false;
  const auto* stream=r.format->streams[0];const auto* par=stream->codecpar;
  if(!par||par->codec_type!=AVMEDIA_TYPE_AUDIO||par->sample_rate!=Rate||!stereo(par->ch_layout)||stream->time_base.num!=1||stream->time_base.den!=Rate||
     stream->start_time!=0||stream->duration==AV_NOPTS_VALUE||stream->duration<=0)return false;
  const auto expected=av_rescale_q(stream->duration,stream->time_base,AVRational{1,Rate});
  if(expected<=0||expected>MaxFrames)return false;
  switch(par->codec_id){
    case AV_CODEC_ID_AAC:out.codec=Codec::aac;break;
    case AV_CODEC_ID_PCM_S16LE:out.codec=Codec::pcm_le;break;
    case AV_CODEC_ID_PCM_S16BE:out.codec=Codec::pcm_be;break;
    default:return false;
  }
  auto* decoder=avcodec_find_decoder(par->codec_id);if(!decoder)return false;
  r.codec=avcodec_alloc_context3(decoder);if(!r.codec||avcodec_parameters_to_context(r.codec,par)<0)return false;
  r.codec->pkt_timebase=stream->time_base;r.codec->thread_count=1;
  r.codec->err_recognition=AV_EF_EXPLODE;
  if(avcodec_open2(r.codec,decoder,nullptr)<0)return false;
  r.packet=av_packet_alloc();r.frame=av_frame_alloc();if(!r.packet||!r.frame)return false;
  out.rate=Rate;out.channels=Channels;out.pcm.reserve(std::size_t(expected)*2);
  int rc;
  while((rc=av_read_frame(r.format,r.packet))>=0){
    const bool valid=r.packet->stream_index==0&&r.packet->size>0&&!(r.packet->flags&AV_PKT_FLAG_CORRUPT)&&out.packets<MaxPackets;
    if(!valid)return false;
    ++out.packets;
    const int sent=avcodec_send_packet(r.codec,r.packet);av_packet_unref(r.packet);
    if(sent<0||!receive(r,stream->time_base,out,false))return false;
  }
  if(rc!=AVERROR_EOF||r.io->error<0||!out.packets||avcodec_send_packet(r.codec,nullptr)<0||
     !receive(r,stream->time_base,out,true)||out.frames!=expected||out.pcm.size()!=std::size_t(expected)*2||
     out.first_pts_samples!=0||out.last_end_samples!=expected)return false;
  return true;
}
}
bool decode_audio_mp4(const std::uint8_t* bytes,std::size_t size,DecodedAudio& out){
  out={};if(!bytes||size<32||size>MaxBytes)return false;
  Input in{bytes,size,0};DecodedAudio candidate;
  if(!decode(in,candidate))return false;
  out=std::move(candidate);return true;
}
}
