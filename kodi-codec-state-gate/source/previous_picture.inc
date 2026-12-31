/* Gate mirato: metodi originali Kodi e decoder FFmpeg effettivo. */
#define main KodiPreviousBufferGateMain
#include "../../kodi-buffer-gate/source/main.cpp"
#undef main
#include "kodi_picture_original.h"
#include "picture_bridge.h"
extern "C" {
#include <libavutil/dict.h>
#include <libavutil/mem.h>
#include <libavutil/video_enc_params.h>
}
namespace {
void init_picture(VideoPicture& p)
{
    p.Reset();
    // Reset originale non inizializza questi campi inattivi.
    p.m_originalColorPrimaries=AVCOL_PRI_UNSPECIFIED;
    p.pixelFormat=AV_PIX_FMT_NONE;
    p.displayMetadata={};
    p.lightMetadata={};
}
struct PictureState {
    bool hw;
    std::shared_ptr<CVideoBufferPoolFFmpeg> pool;
    CDataCacheCore cache;
    CProcessInfo process;
    CDVDVideoCodecFFmpeg common;
    VideoPicture held;
    unsigned count=0,reuse=0;
    int first_id=-1,other_id=-1;
    explicit PictureState(bool hardware):hw(hardware),
       pool(std::make_shared<CVideoBufferPoolFFmpeg>()),process(&cache),common(process)
    {init_picture(held);process.SetVideoDAR(0);}
};
int picture_sink(void *opaque,AVCodecContext* ctx,const AVCodecParameters* par,
                 AVFrame* frame,unsigned index,int64_t pending_dts)
{
    auto& s=*static_cast<PictureState*>(opaque);
    if(!ctx||!par||!frame||!frame->buf[0]||index!=s.count)return AVERROR_INVALIDDATA;
    VideoPicture p,ref,params;
    init_picture(p);init_picture(ref);init_picture(params);
    s.common.m_pFrame=frame;
    s.common.m_pCodecContext=ctx;
    auto& hints=s.common.m_hints;
    hints.colorPrimaries=par->color_primaries;
    hints.colorTransferCharacteristic=par->color_trc;
    hints.colorSpace=par->color_space;
    hints.colorRange=par->color_range;
    hints.hdrType=StreamHdrType::HDR_TYPE_NONE;
    s.common.m_dts=pending_dts==AV_NOPTS_VALUE?
        static_cast<double>(DVD_NOPTS_VALUE):static_cast<double>(pending_dts);
    const double expected_dts=s.common.m_dts;
    auto prim=ctx->color_primaries==AVCOL_PRI_UNSPECIFIED?par->color_primaries:ctx->color_primaries;
    bool ok=s.common.GetPictureCommon(&p)&&p.iWidth==W&&p.iHeight==H&&
        p.iDisplayWidth==W&&p.iDisplayHeight==H&&p.pts==index*40000.0&&
        p.dts==expected_dts&&s.common.m_dts==DVD_NOPTS_VALUE&&
        p.iRepeatPicture==0&&p.iFlags==0&&p.colorBits==8&&p.stereoMode.empty()&&
        p.pixelFormat==ctx->sw_pix_fmt&&p.pict_type==frame->pict_type&&
        p.m_originalColorPrimaries==prim&&
        p.color_primaries==(prim==AVCOL_PRI_UNSPECIFIED?AVCOL_PRI_BT470BG:prim)&&
        p.color_transfer==(ctx->color_trc==AVCOL_TRC_UNSPECIFIED?par->color_trc:ctx->color_trc)&&
        p.color_space==(ctx->colorspace==AVCOL_SPC_UNSPECIFIED?par->color_space:ctx->colorspace)&&
        p.color_range==(ctx->color_range==AVCOL_RANGE_JPEG||ctx->pix_fmt==AV_PIX_FMT_YUVJ420P||
                        par->color_range==AVCOL_RANGE_JPEG)&&
        p.hdrType==StreamHdrType::HDR_TYPE_NONE&&!p.hasDisplayMetadata&&!p.hasLightMetadata&&
        !p.qp_table&&s.process.GetVideoDAR()==2.0f&&s.cache.GetVideoDAR()==2.0f;
    if(!ok){OSReport("KODI_PICTURE_TRACE common_check_failed hw=%u index=%u size=%ux%u display=%ux%u flags=%08x pts=%lld dts=%lld expected_dts=%lld dar=%f fmt=%d\n",
        (unsigned)s.hw,index,p.iWidth,p.iHeight,p.iDisplayWidth,p.iDisplayHeight,p.iFlags,
        (long long)p.pts,(long long)p.dts,(long long)expected_dts,
        (double)s.process.GetVideoDAR(),(int)p.pixelFormat);
        av_freep(&p.qp_table);return AVERROR_INVALIDDATA;}
    auto* buffer=static_cast<CVideoBufferFFmpeg*>(s.pool->Get());
    if(!buffer)return AVERROR(ENOMEM);
    int id=buffer->GetId();
    p.videoBuffer=buffer;
    buffer->SetRef(frame);
    uint32_t crc[3]{};
    if(frame->buf[0]||frame->data[0]||frame->opaque_ref||
        !check_buffer(buffer,index,s.hw,crc))return AVERROR_INVALIDDATA;
    ref.CopyRef(p);
    params.CopyRef(p);
    params.SetParams(p); // rilascia il proprio riferimento, conserva metadata.
    if(ref.videoBuffer!=buffer||!ref.IsSameParams(p)||params.videoBuffer||
        !params.IsSameParams(p)||params.pts!=p.pts)return AVERROR_INVALIDDATA;
    p.Reset(); // il riferimento del decoder viene rilasciato.
    if(p.videoBuffer||!check_buffer(ref.videoBuffer,index,s.hw))return AVERROR_INVALIDDATA;
    if(!index){s.first_id=id;s.held.CopyRef(ref);}
    else {
        if(id==s.first_id)return AVERROR_INVALIDDATA;
        if(id==s.other_id)++s.reuse;
        s.other_id=id;
    }
    ref.Reset();
    if(!check_buffer(s.held.videoBuffer,0,s.hw))return AVERROR_INVALIDDATA;
    ++s.count;
    OSReport("KODI_WIIU_PICTURE_FRAME hw=%u index=%u id=%d pts=%lld width=%d height=%d display=%dx%d crc=%08x/%08x/%08x dar=1 copy=1 params=1 moved=1 dts=1\n",
        (unsigned)s.hw,index,id,(long long)params.pts,W,H,W,H,crc[0],crc[1],crc[2]);
    return 0;
}
bool picture_pool(bool hw)
{
    PictureState s(hw);
    std::weak_ptr<IVideoBufferPool> weak=s.pool;
    if(KodiDecodeToPicture(hw,picture_sink,&s)!=0||s.count!=FIXTURE_FRAMES||
        s.reuse!=FIXTURE_FRAMES-2||s.held.pts!=0||!check_buffer(s.held.videoBuffer,0,hw))return false;
    s.common.m_pFrame=nullptr;s.common.m_pCodecContext=nullptr;
    OSReport("KODI_WIIU_PICTURE_HELD hw=%u after_decoder_close=1 pts=0 copy=%u reuse=%u\n",
        (unsigned)hw,s.count,s.reuse);
    s.pool.reset();
    if(weak.expired())return false;
    std::atomic<bool> workerOk{false};
    std::thread worker([&]{
        VideoPicture r;init_picture(r);r.CopyRef(s.held);
        s.held.Reset();
        workerOk.store(!weak.expired()&&check_buffer(r.videoBuffer,0,hw)&&r.pts==0);
        // Il distruttore originale di r rilascia l'ultimo riferimento.
    });
    worker.join();
    bool ok=weak.expired()&&workerOk.load();
    if(ok)OSReport("KODI_WIIU_PICTURE_POOL hw=%u weak_alive=1 destructor_expired=1 worker=1\n",(unsigned)hw);
    return ok;
}
bool picture_metadata()
{
    CDataCacheCore cache;
    CProcessInfo process(&cache);
    process.SetVideoDAR(0);
    CDVDVideoCodecFFmpeg common(process);
    AVFrame* frame=av_frame_alloc();
    AVCodecContext* codec=avcodec_alloc_context3(nullptr);
    VideoPicture p,params;
    init_picture(p);init_picture(params);
    bool ok=false;
    do {
        if(!frame||!codec||common.GetPictureCommon(&p))break;
        common.m_pFrame=frame;common.m_pCodecContext=codec;
        frame->width=101;frame->height=53;frame->sample_aspect_ratio={3,4};
        codec->coded_width=96;codec->coded_height=48;
        codec->pix_fmt=codec->sw_pix_fmt=AV_PIX_FMT_YUV420P10;
        codec->color_primaries=AVCOL_PRI_UNSPECIFIED;
        codec->color_trc=AVCOL_TRC_UNSPECIFIED;
        codec->colorspace=AVCOL_SPC_UNSPECIFIED;
        auto& h=common.m_hints;
        h.colorPrimaries=AVCOL_PRI_UNSPECIFIED;h.colorRange=AVCOL_RANGE_JPEG;
        h.colorSpace=AVCOL_SPC_BT2020_NCL;h.colorTransferCharacteristic=AVCOL_TRC_SMPTE2084;
        h.hdrType=StreamHdrType::HDR_TYPE_HDR10;
        h.masteringMetadata=std::make_shared<AVMasteringDisplayMetadata>();
        h.contentLightMetadata=std::make_shared<AVContentLightMetadata>();
        h.masteringMetadata->max_luminance={400,1};
        h.masteringMetadata->min_luminance={1,100};
        h.contentLightMetadata->MaxCLL=500;h.contentLightMetadata->MaxFALL=200;
        auto* md=av_mastering_display_metadata_create_side_data(frame);
        auto* light=av_content_light_metadata_create_side_data(frame);
        auto* qp=av_video_enc_params_create_side_data(frame,AV_VIDEO_ENC_PARAMS_MPEG2,28);
        if(!md||!light||!qp||av_dict_set(&frame->metadata,"stereo_mode","left_right",0)<0)break;
        md->max_luminance={1000,1};md->min_luminance={1,1000};md->has_luminance=1;
        light->MaxCLL=900;light->MaxFALL=300;
        qp->qp=20;
        for(unsigned i=0;i<28;++i)av_video_enc_params_block(qp,i)->delta_qp=(int)(i%5)-2;
        frame->repeat_pict=2;frame->interlaced_frame=1;frame->top_field_first=1;
        frame->best_effort_timestamp=123456;
        common.m_dts=333;common.m_requestSkipDeint=true;
        common.m_codecControlFlags=DVD_CODEC_CTRL_DROP;
        if(!common.GetPictureCommon(&p)||p.iWidth!=96||p.iHeight!=48||
            p.iDisplayWidth!=72||p.iDisplayHeight!=48||process.GetVideoDAR()!=1.5f||
            cache.GetVideoDAR()!=1.5f||p.pts!=123456||p.dts!=DVD_NOPTS_VALUE||
            p.iRepeatPicture!=1||p.iFlags!=(DVP_FLAG_INTERLACED|DVP_FLAG_TOP_FIELD_FIRST|
                DVP_FLAG_DROPPED|DVD_CODEC_CTRL_SKIPDEINT|DVD_CODEC_CTRL_DROP)||
            common.m_requestSkipDeint||common.m_skippedDeint!=1||p.colorBits!=10||
            p.pixelFormat!=AV_PIX_FMT_YUV420P10||p.color_primaries!=AVCOL_PRI_BT470BG||
            p.m_originalColorPrimaries!=AVCOL_PRI_UNSPECIFIED||p.color_range!=1||
            p.color_transfer!=AVCOL_TRC_SMPTE2084||p.color_space!=AVCOL_SPC_BT2020_NCL||
            p.stereoMode!="left_right"||p.hdrType!=StreamHdrType::HDR_TYPE_HDR10||
            !p.hasDisplayMetadata||!p.hasLightMetadata||
            p.displayMetadata.max_luminance.num!=1000||p.lightMetadata.MaxCLL!=900||
            !p.qp_table||p.qstride!=7||p.qscale_type!=AV_VIDEO_ENC_PARAMS_MPEG2)break;
        bool table=true;
        for(unsigned i=0;i<28;++i)table&=p.qp_table[i]==18+(int)(i%5);
        if(!table)break;
        av_freep(&p.qp_table);
        av_frame_remove_side_data(frame,AV_FRAME_DATA_VIDEO_ENC_PARAMS);
        params.SetParams(p);
        if(!params.IsSameParams(p))break;
        params.displayMetadata.max_luminance.den=2;
        if(params.IsSameParams(p))break;
        if(!common.GetPictureCommon(&p)||p.iRepeatPicture!=-0.5||
            p.pts!=DVD_NOPTS_VALUE||p.dts!=DVD_NOPTS_VALUE||common.m_skippedDeint!=1||
            (p.iFlags&DVD_CODEC_CTRL_SKIPDEINT))break;
        av_frame_remove_side_data(frame,AV_FRAME_DATA_MASTERING_DISPLAY_METADATA);
        av_frame_remove_side_data(frame,AV_FRAME_DATA_CONTENT_LIGHT_LEVEL);
        av_dict_free(&frame->metadata);
        frame->repeat_pict=frame->interlaced_frame=frame->top_field_first=0;
        frame->best_effort_timestamp=234567;common.m_dts=111;common.m_codecControlFlags=0;
        codec->pix_fmt=codec->sw_pix_fmt=AV_PIX_FMT_YUV420P12;
        codec->color_primaries=AVCOL_PRI_BT709;
        if(!common.GetPictureCommon(&p)||p.pts!=234567||p.dts!=111||p.iFlags||
           p.iRepeatPicture!=0||!p.stereoMode.empty()||p.colorBits!=12||
           p.color_primaries!=AVCOL_PRI_BT709||p.m_originalColorPrimaries!=AVCOL_PRI_BT709||
           !p.hasDisplayMetadata||!p.hasLightMetadata||p.displayMetadata.max_luminance.num!=400||
           p.lightMetadata.MaxCLL!=500||p.qp_table)break;
        ok=true;
    } while(false);
    av_freep(&p.qp_table);
    av_frame_free(&frame);avcodec_free_context(&codec);
    if(ok)OSReport("KODI_WIIU_PICTURE_META crop=1 sar=1 dar_cache=1 side_data=1 hints=1 duplicate=1 compare=1 flags=1 qtable=1\n");
    return ok;
}
}
int KodiPreviousPictureGateMain()
{
    WHBProcInit();
    bool ok=allocation_probe("before_lock",false);
    if(ok)ok=lock_gate();
    OSReport("KODI_BUFFER_TRACE lock_gate_return ok=%u\n",(unsigned)ok);
    if(ok)ok=allocation_probe("after_join",true);
    if(ok)ok=pool_gate(true);
    if(ok)ok=pool_gate(false);
    OSReport("KODI_WIIU_KODIBUF_%s rc=%d (original Kodi buffer methods, not full player)\n",
        ok?"PASS":"FAIL",ok?0:1);
    if(ok)ok=picture_metadata();
    if(ok)ok=picture_pool(true);
    if(ok)ok=picture_pool(false);
    OSReport("KODI_WIIU_PICTURE_%s rc=%d (bounded original methods, not full VideoPlayer)\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
