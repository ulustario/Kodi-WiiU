// SPDX-License-Identifier: GPL-2.0-or-later
#include "original_bridge.hpp"
#include "kodi_original_pool.inc"
#include "kodi_picture_original.h"
#include "cores/VideoPlayer/DVDDemuxers/DVDDemuxUtils.h"
#include "ConversionMatrix.h"
#include "local_playback.h"
#include "fixture_h264.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <deque>
extern "C" {
#include <libavutil/mem.h>
#include <libavutil/mathematics.h>
}
namespace kodiwiiu::mixed {
namespace {
using kodi_local_playback::DecodedFrameView;
constexpr int W=FIXTURE_WIDTH,H=FIXTURE_HEIGHT;
#include "picture_helpers.inc"
struct DemuxFree {void operator()(DemuxPacket* p)const{CDVDDemuxUtils::FreeDemuxPacket(p);}};
struct PacketFree {void operator()(AVPacket* p)const{av_packet_free(&p);}};
std::uint32_t little32(const std::uint8_t* v){return std::uint32_t(v[0])|(std::uint32_t(v[1])<<8)|(std::uint32_t(v[2])<<16)|(std::uint32_t(v[3])<<24);}
}
struct OriginalBridge::Impl {
 BridgeStats stats;
 std::shared_ptr<CVideoBufferPoolFFmpeg> pool=std::make_shared<CVideoBufferPoolFFmpeg>();
 CDataCacheCore cache;CProcessInfo process;CDVDVideoCodecFFmpeg common;
 VideoPicture held;
 int first=-1,other=-1;
 Impl():process(&cache),common(process){init_picture(held);process.SetVideoDAR(0);}
};
OriginalBridge::OriginalBridge():p(std::make_unique<Impl>()){}
OriginalBridge::~OriginalBridge()=default;
BridgeStats OriginalBridge::stats()const{return p->stats;}
bool OriginalBridge::packet(AVPacket& src,AVRational tb,bool video){
 if(src.size<=0||!src.data||src.opaque_ref||src.opaque||src.stream_index<0||tb.num!=1||tb.den<=0)return false;
 const auto bounded=[tb](int64_t x){return x==AV_NOPTS_VALUE||(x>=-tb.den&&x<=tb.den);};
 if(!bounded(src.pts)||!bounded(src.dts)||src.duration<=0||src.duration>tb.den)return false;
 std::unique_ptr<DemuxPacket,DemuxFree> d(CDVDDemuxUtils::AllocateDemuxPacket(src.size));
 if(!d||!d->pData||d->cryptoInfo||reinterpret_cast<std::uintptr_t>(d->pData)%16)return false;
 d->iSize=src.size;d->iStreamId=src.stream_index;
 memcpy(d->pData,src.data,src.size);
 // Il priming AAC mantiene PTS/DTS nativi negativi. Non chiamiamo
 // ConvertTimestamp di ReadInternal: può troncarli a zero vicino allo start.
 d->pts=src.pts==AV_NOPTS_VALUE?static_cast<double>(DVD_NOPTS_VALUE):DVD_SEC_TO_TIME(double(src.pts)*tb.num/tb.den);
 d->dts=src.dts==AV_NOPTS_VALUE?static_cast<double>(DVD_NOPTS_VALUE):DVD_SEC_TO_TIME(double(src.dts)*tb.num/tb.den);
 d->duration=DVD_SEC_TO_TIME(double(src.duration)*tb.num/tb.den);
 if(!std::all_of(d->pData+d->iSize,d->pData+d->iSize+AV_INPUT_BUFFER_PADDING_SIZE,[](std::uint8_t v){return v==0;}))return false;
 CDVDDemuxUtils::StoreSideData(d.get(),&src);
 if(d->iSideDataElems!=src.side_data_elems)return false;
 if(src.side_data_elems&&(!d->pSideData||d->pSideData==src.side_data))return false;
 auto* side=static_cast<AVPacketSideData*>(d->pSideData);
 std::unique_ptr<AVPacket,PacketFree> dst(av_packet_alloc());
 if(!dst||av_new_packet(dst.get(),d->iSize)<0)return false;
 memcpy(dst->data,d->pData,d->iSize);
 // La durata e i timestamp dei due clock sono mantenuti nelle unità
 // originali: rescaling video in microsecondi resta nel demux misto.
 const auto restore=[tb](double us){return static_cast<int64_t>(std::llround(us*tb.den/(double(DVD_TIME_BASE)*tb.num)));};
 dst->pts=d->pts==static_cast<double>(DVD_NOPTS_VALUE)?AV_NOPTS_VALUE:restore(d->pts);
 dst->dts=d->dts==static_cast<double>(DVD_NOPTS_VALUE)?AV_NOPTS_VALUE:restore(d->dts);
 dst->duration=restore(d->duration);dst->pos=src.pos;dst->flags=src.flags;dst->time_base=src.time_base;dst->stream_index=d->iStreamId;
 if(dst->pts!=src.pts||dst->dts!=src.dts||dst->duration!=src.duration)return false;
 for(int i=0;i<d->iSideDataElems;++i){
  if(side[i].type!=src.side_data[i].type||side[i].size!=src.side_data[i].size||side[i].data==src.side_data[i].data||
     memcmp(side[i].data,src.side_data[i].data,side[i].size))return false;
  auto* copy=av_packet_new_side_data(dst.get(),side[i].type,side[i].size);
  if(!copy)return false;
  memcpy(copy,side[i].data,side[i].size);
  if(side[i].type==AV_PKT_DATA_SKIP_SAMPLES){
   if(video||side[i].size<10)return false;
   p->stats.skip_samples+=little32(copy);
  }
 }
 if(dst->size!=src.size||memcmp(dst->data,src.data,src.size)||dst->side_data_elems!=src.side_data_elems)return false;
 // Entrambi i proprietari originari sono liberati prima del decoder.
 // Il decoder riceve il nuovo packet owning derivato da DemuxPacket.
 d.reset();av_packet_unref(&src);av_packet_move_ref(&src,dst.get());
 ++p->stats.packets;++p->stats.padding;
 if(video)++p->stats.video_packets;else ++p->stats.audio_packets;
 if(src.side_data_elems)++p->stats.side_packets;
 return true;
}
bool OriginalBridge::picture(AVCodecContext* ctx,const AVCodecParameters* par,AVFrame* frame,unsigned index){
 auto& s=*p;
 if(!ctx||!par||!frame||index!=s.stats.pictures||frame->format!=AV_PIX_FMT_YUV420P||frame->width!=W||frame->height!=H)return false;
 const auto duration=frame->duration;
 VideoPicture pic,ref;init_picture(pic);init_picture(ref);
 s.common.m_pFrame=frame;s.common.m_pCodecContext=ctx;
 auto& hints=s.common.m_hints;
 hints.colorPrimaries=par->color_primaries;hints.colorTransferCharacteristic=par->color_trc;hints.colorSpace=par->color_space;hints.colorRange=par->color_range;hints.hdrType=StreamHdrType::HDR_TYPE_NONE;
 s.common.m_dts=frame->pkt_dts==AV_NOPTS_VALUE?static_cast<double>(DVD_NOPTS_VALUE):static_cast<double>(frame->pkt_dts);
 const bool mapped=s.common.GetPictureCommon(&pic);
 s.common.m_pFrame=nullptr;s.common.m_pCodecContext=nullptr;
 if(!mapped||pic.iWidth!=W||pic.iHeight!=H||pic.iDisplayWidth!=W||pic.iDisplayHeight!=H||pic.pts!=index*40000.0||pic.colorBits!=8||pic.hdrType!=StreamHdrType::HDR_TYPE_NONE||pic.hasDisplayMetadata||pic.hasLightMetadata||pic.qp_table||duration!=40000||s.process.GetVideoDAR()!=2.0f||s.cache.GetVideoDAR()!=2.0f){av_freep(&pic.qp_table);return false;}
 auto* b=static_cast<CVideoBufferFFmpeg*>(s.pool->Get());if(!b)return false;
 pic.videoBuffer=b;const int id=b->GetId();b->SetRef(frame);
 if(frame->buf[0]||frame->data[0]||frame->opaque_ref)return false;
 ref.CopyRef(pic);pic.Reset();if(pic.videoBuffer||ref.videoBuffer!=b)return false;
 DecodedFrameView v{};v.index=index;v.width=W;v.height=H;
 if(!view_buffer(ref.videoBuffer,index,v)||!matrix(ref,v))return false;
 if(!index){s.first=id;s.held.CopyRef(ref);}else{if(id==s.first)return false;if(id==s.other)++s.stats.reused;s.other=id;}
 ++s.stats.pictures;ref.Reset();DecodedFrameView first{};
 return view_buffer(s.held.videoBuffer,0,first);
}
bool OriginalBridge::complete(){
 auto& s=*p;DecodedFrameView first{};std::weak_ptr<IVideoBufferPool> weak=s.pool;
 s.stats.held=s.held.videoBuffer&&s.held.pts==0&&view_buffer(s.held.videoBuffer,0,first);
 s.pool.reset();const bool alive=!weak.expired();s.held.Reset();
 s.stats.released=alive&&weak.expired();
 return s.stats.held&&s.stats.released&&s.stats.pictures==8&&s.stats.reused==6;
}
}
