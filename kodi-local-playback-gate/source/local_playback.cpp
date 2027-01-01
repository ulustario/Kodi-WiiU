// SPDX-License-Identifier: GPL-2.0-or-later
#include "local_playback.h"
#include <array>
#include <cmath>
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <deque>
#include <memory>
extern "C" {
#include <libavutil/error.h>
#include <libavutil/mem.h>
}
#include "kodi_original_pool.inc"
#include "kodi_picture_original.h"
#include "picture_bridge.h"
#include "ConversionMatrix.h"
#include "fixture_h264.h"

namespace kodi_local_playback {
namespace {
constexpr int W=FIXTURE_WIDTH,H=FIXTURE_HEIGHT;
void init_picture(VideoPicture& p) {
 p.Reset();
 // Come il gate originale, inizializzare esplicitamente i campi non inizializzati da Reset.
 p.m_originalColorPrimaries=AVCOL_PRI_UNSPECIFIED;p.pixelFormat=AV_PIX_FMT_NONE;p.displayMetadata={};p.lightMetadata={};
}
uint32_t crc(const uint8_t* p,int stride,int w,int h) {
 uint32_t v=UINT32_C(0xffffffff);
 for(int y=0;y<h;++y){for(int x=0;x<w;++x){v^=p[x];for(unsigned b=0;b<8;++b)v=(v>>1)^((v&1)?UINT32_C(0xedb88320):0);}p+=stride;}
 return v^UINT32_C(0xffffffff);
}
bool view_buffer(CVideoBuffer* b,unsigned index,DecodedFrameView& view) {
 if(!b||index>=FIXTURE_FRAMES||b->GetFormat()!=AV_PIX_FMT_YUV420P)return false;
 uint8_t* src[YuvImage::MAX_PLANES]{};int stride[YuvImage::MAX_PLANES]{};
 b->GetPlanes(src);b->GetStrides(stride);
 for(int i=0;i<3;++i){const int w=i?W/2:W,h=i?H/2:H;if(!src[i]||stride[i]<w)return false;
  view.plane[i]=src[i];view.stride[i]=stride[i];view.crc[i]=crc(src[i],stride[i],w,h);
  if(view.crc[i]!=fixture_crc[index][i])return false;
 }
 return true;
}
bool matrix(VideoPicture& p,DecodedFrameView& view) {
 // Stessa selezione fallback originale BaseYUV2RGBGLSLShader::SetColParams
 // per la risoluzione e stessa matrice originale; nessun HDR/primaries conversion.
 auto space=p.color_space;
 if(space==AVCOL_SPC_UNSPECIFIED)space=(p.iWidth>1024||p.iHeight>=600)?AVCOL_SPC_BT709:AVCOL_SPC_BT470BG;
 if(space!=AVCOL_SPC_BT470BG&&space!=AVCOL_SPC_SMPTE170M&&space!=AVCOL_SPC_BT709)return false;
 view.source_color_space=space;view.full_range=p.color_range;
 CConvertMatrix m;
 m.SetSourceColorSpace(space).SetSourceBitDepth(p.colorBits).SetSourceLimitedRange(!p.color_range)
  .SetSourceTextureBitDepth(8).SetDestinationContrast(1).SetDestinationBlack(0).SetDestinationLimitedRange(false);
 auto v=m.GetYuvMat();
 std::memcpy(view.yuv_to_rgb,v.ToRaw(),sizeof(view.yuv_to_rgb));
 for(float x:view.yuv_to_rgb)if(!std::isfinite(x))return false;
 return true;
}
struct State {
 Presenter callback;void* context;
 PlaybackResult result;
 std::shared_ptr<CVideoBufferPoolFFmpeg> pool=std::make_shared<CVideoBufferPoolFFmpeg>();
 CDataCacheCore cache;CProcessInfo process;CDVDVideoCodecFFmpeg common;
 VideoPicture held;
 bool stopped=false;int first_id=-1,other_id=-1;
 State(Presenter cb,void* ctx):callback(cb),context(ctx),process(&cache),common(process){init_picture(held);process.SetVideoDAR(0);}
};
int receive(void* opaque,AVCodecContext* ctx,const AVCodecParameters* par,AVFrame* frame,unsigned index,int64_t pending_dts) {
 auto& s=*static_cast<State*>(opaque);
 if(!ctx||!par||!frame||!frame->buf[0]||index!=s.result.decoded||frame->format!=AV_PIX_FMT_YUV420P||frame->width!=W||frame->height!=H)return AVERROR_INVALIDDATA;
 const int64_t duration=frame->duration;
 VideoPicture p,ref;init_picture(p);init_picture(ref);
 s.common.m_pFrame=frame;s.common.m_pCodecContext=ctx;
 auto& hints=s.common.m_hints;
 hints.colorPrimaries=par->color_primaries;hints.colorTransferCharacteristic=par->color_trc;hints.colorSpace=par->color_space;hints.colorRange=par->color_range;hints.hdrType=StreamHdrType::HDR_TYPE_NONE;
 s.common.m_dts=pending_dts==AV_NOPTS_VALUE?static_cast<double>(DVD_NOPTS_VALUE):static_cast<double>(pending_dts);
 if(!s.common.GetPictureCommon(&p)||p.iWidth!=W||p.iHeight!=H||p.iDisplayWidth!=W||p.iDisplayHeight!=H||p.pts!=index*40000.0||p.colorBits!=8||p.hdrType!=StreamHdrType::HDR_TYPE_NONE||p.hasDisplayMetadata||p.hasLightMetadata||p.qp_table||duration!=40000||s.process.GetVideoDAR()!=2.0f||s.cache.GetVideoDAR()!=2.0f){av_freep(&p.qp_table);return AVERROR_INVALIDDATA;}
 auto* b=static_cast<CVideoBufferFFmpeg*>(s.pool->Get());if(!b)return AVERROR(ENOMEM);
 p.videoBuffer=b;const int id=b->GetId();b->SetRef(frame);
 if(frame->buf[0]||frame->data[0]||frame->opaque_ref)return AVERROR_INVALIDDATA;
 ref.CopyRef(p);p.Reset();
 if(p.videoBuffer||ref.videoBuffer!=b)return AVERROR_INVALIDDATA;
 DecodedFrameView view{};view.index=index;view.width=W;view.height=H;view.format=PixelFormat::YUV420P;view.pts_us=static_cast<int64_t>(ref.pts);view.duration_us=duration;
 if(!view_buffer(ref.videoBuffer,index,view)||!matrix(ref,view))return AVERROR_INVALIDDATA;
 if(!index){s.first_id=id;s.held.CopyRef(ref);}else{if(id==s.first_id)return AVERROR_INVALIDDATA;if(id==s.other_id)++s.result.reused;s.other_id=id;}
 ++s.result.decoded;
 if(!s.stopped){
   auto action=s.callback(s.context,view);
   if(action==PresentDecision::Failed)return AVERROR_EXTERNAL;
   if(action==PresentDecision::Stop)s.stopped=true;
   else if(action==PresentDecision::Continue)++s.result.presented;
   else return AVERROR_INVALIDDATA;
 }
 ref.Reset();
 DecodedFrameView first{};if(!view_buffer(s.held.videoBuffer,0,first))return AVERROR_INVALIDDATA;
 return 0;
}
}
PlaybackResult PlayFixture(Presenter callback,void* context) {
 if(!callback){PlaybackResult result;result.ffmpeg_rc=AVERROR(EINVAL);return result;}
 State s(callback,context);std::weak_ptr<IVideoBufferPool> weak=s.pool;
 s.result.ffmpeg_rc=KodiDecodeToPicture(false,receive,&s);
 s.common.m_pFrame=nullptr;s.common.m_pCodecContext=nullptr;
 DecodedFrameView first{};
 s.result.held_after_decoder_close=s.held.videoBuffer&&s.held.pts==0&&view_buffer(s.held.videoBuffer,0,first);
 s.pool.reset();const bool alive=!weak.expired();s.held.Reset();
 s.result.pool_released=alive&&weak.expired();
 if(s.result.ffmpeg_rc==0&&s.result.decoded==FIXTURE_FRAMES&&s.result.reused==FIXTURE_FRAMES-2&&s.result.held_after_decoder_close&&s.result.pool_released){
  if(s.stopped)s.result.status=PlaybackStatus::Stopped;
  else if(s.result.presented==FIXTURE_FRAMES)s.result.status=PlaybackStatus::Complete;
 }
 return s.result;
}
}
