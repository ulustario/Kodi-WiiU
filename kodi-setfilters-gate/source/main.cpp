/* FilterOpen/FilterProcess originali Kodi con AVFrame e graph effettivi. */
#include "kodi_picture_original.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include "filter_fixture.h"
#include <coreinit/debug.h>
#include <whb/proc.h>
extern "C" {
#include <libavfilter/buffersink.h>
#include <libavutil/mathematics.h>
}
#include <string>

static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
namespace {
using VC=CDVDVideoCodec::VCReturn;
struct FilterState {
    CDataCacheCore cache;
    CProcessInfo process;
    CDVDVideoCodecFFmpeg codec;
    AVCodecContext *ctx;
    AVFrame *output,*filtered;
    FilterState():process(&cache),codec(process),ctx(avcodec_alloc_context3(nullptr)),
        output(av_frame_alloc()),filtered(av_frame_alloc())
    {
        if(ctx) {
            ctx->width=KODI_FILTER_W;ctx->height=KODI_FILTER_H;
            ctx->pix_fmt=ctx->sw_pix_fmt=AV_PIX_FMT_YUV420P;
            ctx->time_base=AVRational{1,25};ctx->sample_aspect_ratio=AVRational{1,1};
        }
        codec.m_pCodecContext=ctx;codec.m_pFrame=output;codec.m_pFilterFrame=filtered;
    }
    ~FilterState()
    {
        codec.FilterClose();
        av_frame_free(&output);av_frame_free(&filtered);avcodec_free_context(&ctx);
    }
    bool ready() const {return ctx&&output&&filtered;}
    int open(const std::string& filters,bool scale,AVPixelFormat format)
    {
        codec.m_formats={format,AV_PIX_FMT_NONE};
        codec.m_filters=filters;
        return codec.FilterOpen(filters,scale);
    }
    bool deint(const std::string& value)
    {return process.GetVideoDeintMethod()==value&&cache.GetVideoDeintMethod()==value;}
    bool graph_live() const
    {return codec.m_pFilterGraph&&codec.m_pFilterIn&&codec.m_pFilterOut;}
    bool close()
    {
        codec.FilterClose();codec.FilterClose();
        return !codec.m_pFilterGraph&&!codec.m_pFilterIn&&!codec.m_pFilterOut;
    }
    bool pts(int64_t wanted) const
    {
        AVRational tb=av_buffersink_get_time_base(codec.m_pFilterOut);
        return output->pts!=AV_NOPTS_VALUE&&tb.num>0&&tb.den>0&&
            av_compare_ts(output->pts,tb,wanted,AVRational{1,25})==0;
    }
    bool frame_moved() const
    {
        return output->buf[0]&&output->data[0]&&!filtered->buf[0]&&!filtered->data[0];
    }
};
bool empty_gate()
{
    FilterState s;
    if(!s.ready())return false;
    s.cache.SetVideoDeintMethod("cache-seed");
    if(s.cache.GetVideoDeintMethod()!="cache-seed"||s.open("",false,AV_PIX_FMT_YUV420P)!=0||s.graph_live())return false;
    if(s.open("null",false,AV_PIX_FMT_YUV420P)<0||!s.graph_live()||!s.deint("none"))
        return false;
    if(s.open("",false,AV_PIX_FMT_YUV420P)!=0||s.graph_live()||!s.deint("none")||!s.close())
        return false;
    OSReport("KODI_WIIU_FILTER_CORE_EMPTY skip=1 close_previous=1 cache_seed=1 cache_none=1\n");
    return true;
}
bool one_filter(const char* label,const char* filters,bool scale,AVPixelFormat format,
                int w,int h,bool constant,unsigned transform,bool post_eof_error)
{
    FilterState s;
    if(!s.ready()||s.open(filters,scale,format)<0||!s.graph_live()||!s.deint("none")||
       s.codec.m_filterEof||s.codec.FilterProcess(nullptr)!=VC::VC_BUFFER||
       s.codec.m_filterEof||s.output->buf[0])return false;
    AVFrame* in=KodiFilterFixture(7,constant,false);
    if(!in)return false;
    VC status=s.codec.FilterProcess(in);
    bool moved=!in->buf[0]&&!in->data[0];
    av_frame_free(&in);
    if(status!=VC::VC_PICTURE||!moved||!s.frame_moved()||!s.pts(7))return false;
    bool pixels=format==AV_PIX_FMT_NV12?KodiFilterValidateNV12(s.output):
        KodiFilterValidatePlanar(s.output,w,h,constant,transform);
    if(!pixels)return false;
    s.codec.SetCodecControl(DVD_CODEC_CTRL_DRAIN);
    status=s.codec.FilterProcess(nullptr);
    s.codec.SetCodecControl(0);
    if(status!=VC::VC_BUFFER||!s.codec.m_filterEof)return false;
    if(post_eof_error) {
        AVFrame *late=KodiFilterFixture(8,constant,false);
        if(!late)return false;
        status=s.codec.FilterProcess(late);
        bool retained=late->buf[0]&&late->data[0];
        av_frame_free(&late);
        if(status!=VC::VC_ERROR||!retained)return false;
        OSReport("KODI_WIIU_FILTER_CORE_POST_EOF rejected=1 input_retained=1\n");
    }
    if(!s.close())return false;
    OSReport("KODI_WIIU_FILTER_CORE_%s width=%d height=%d pixels=1 pts=7 input_moved=1 frame_moved=1 eagain=1 eof=1 cache_none=1 freed=1\n",label,w,h);
    return true;
}
bool bwdif_filter()
{
    FilterState s;
    const std::string mode="bwdif=0:-1:1";
    if(!s.ready()||s.open(mode,false,AV_PIX_FMT_YUV420P)<0||!s.graph_live()||
       !s.deint(mode)||s.codec.m_filterEof)return false;
    unsigned seen=0;
    bool eagain=false;
    auto picture=[&](VC result) {
        if(result==VC::VC_BUFFER){eagain=true;return true;}
        if(result!=VC::VC_PICTURE||seen>=3||!s.frame_moved()||!s.pts(seen)||
            s.output->interlaced_frame||
            !KodiFilterValidatePlanar(s.output,KODI_FILTER_W,KODI_FILTER_H,true,0))return false;
        ++seen;return true;
    };
    if(s.codec.FilterProcess(nullptr)!=VC::VC_BUFFER)return false;
    eagain=true;
    for(unsigned i=0;i<3;++i) {
        AVFrame *in=KodiFilterFixture(i,true,true);
        if(!in)return false;
        VC status=s.codec.FilterProcess(in);
        bool moved=!in->buf[0]&&!in->data[0];
        av_frame_free(&in);
        if(!moved||!picture(status)||s.codec.m_filterEof)return false;
        for(unsigned n=0;status==VC::VC_PICTURE&&n<4;++n) {
            status=s.codec.FilterProcess(nullptr);
            if(!picture(status)||s.codec.m_filterEof)return false;
        }
        if(status!=VC::VC_BUFFER)return false;
    }
    s.codec.SetCodecControl(DVD_CODEC_CTRL_DRAIN);
    VC status=s.codec.FilterProcess(nullptr);
    s.codec.SetCodecControl(0);
    if(!picture(status))return false;
    for(unsigned n=0;!s.codec.m_filterEof&&n<4;++n) {
        status=s.codec.FilterProcess(nullptr);
        if(!picture(status))return false;
    }
    if(seen!=3||!s.codec.m_filterEof||status!=VC::VC_BUFFER||!eagain||!s.deint(mode)||!s.close())
        return false;
    OSReport("KODI_WIIU_FILTER_CORE_BWDIF sent=3 got=3 pts=1 constant_planes=1 progressive=1 input_moved=1 frame_moved=1 eagain=1 eof=1 cache=bwdif=0:-1:1 freed=1\n");
    return true;
}
bool negative_gate()
{
    FilterState s;
    if(!s.ready())return false;
    s.process.SetVideoDeintMethod("preserve");
    if(s.open("kodi_no_such_filter",false,AV_PIX_FMT_YUV420P)>=0||
       !s.graph_live()||!s.deint("preserve")||!s.close())return false;
    OSReport("KODI_WIIU_FILTER_CORE_NEGATIVE unknown_rejected=1 graph_freed=1 cache_preserved=1\n");
    return true;
}
// Decisioni da impostazioni vere e lista di supporto originale.
bool setfilters_gate()
{
    FilterState s;
    if(!s.ready())return false;
    auto defaults=s.process.GetVideoSettings();
    if(defaults.m_InterlaceMethod!=VS_INTERLACEMETHOD_AUTO||defaults.m_PostProcess||
       !s.process.Supports(VS_INTERLACEMETHOD_NONE)||s.process.Supports(VS_INTERLACEMETHOD_AUTO))
        return false;
    s.process.SetSwDeinterlacingMethods();
    if(!s.process.Supports(VS_INTERLACEMETHOD_NONE)||!s.process.Supports(VS_INTERLACEMETHOD_DEINTERLACE)||
       !s.process.Supports(VS_INTERLACEMETHOD_DEINTERLACE_HALF)||
       s.process.GetDeinterlacingMethodDefault()!=VS_INTERLACEMETHOD_DEINTERLACE||
       s.process.GetFallbackDeintMethod()!=VS_INTERLACEMETHOD_DEINTERLACE)return false;
    CRenderInfo render;
    render.m_deintMethods={VS_INTERLACEMETHOD_RENDER_BOB,VS_INTERLACEMETHOD_RENDER_BOB};
    s.process.UpdateRenderInfo(render);
    if(!s.process.Supports(VS_INTERLACEMETHOD_RENDER_BOB))return false;
    std::list<EINTERLACEMETHOD> half={VS_INTERLACEMETHOD_DEINTERLACE_HALF};
    s.process.UpdateDeinterlacingMethods(half);
    if(!s.process.Supports(VS_INTERLACEMETHOD_NONE)||!s.process.Supports(VS_INTERLACEMETHOD_RENDER_BOB)||
       !s.process.Supports(VS_INTERLACEMETHOD_DEINTERLACE_HALF)||s.process.Supports(VS_INTERLACEMETHOD_DEINTERLACE))return false;
    s.process.SetSwDeinterlacingMethods();
    if(!s.process.Supports(VS_INTERLACEMETHOD_RENDER_BOB)||!s.process.Supports(VS_INTERLACEMETHOD_DEINTERLACE))return false;
    OSReport("KODI_WIIU_SET_FILTERS_SUPPORT defaults=1 software=1 render=1 none_inserted=1 restore=1 fallback=1\n");
    struct Case { const char* name; EINTERLACEMETHOD method; bool interlaced; bool rotate; int deg; const char* filters; };
    const Case cases[] = {
        {"AUTO",VS_INTERLACEMETHOD_AUTO,true,false,0,"bwdif=1:-1:1"},
        {"NONE",VS_INTERLACEMETHOD_NONE,true,false,0,""},
        {"HALF",VS_INTERLACEMETHOD_DEINTERLACE_HALF,true,false,0,"bwdif=0:-1:1"},
        {"FULL",VS_INTERLACEMETHOD_DEINTERLACE,true,false,0,"bwdif=1:-1:1"},
        {"PROGRESSIVE",VS_INTERLACEMETHOD_DEINTERLACE,false,false,0,""},
        {"RENDER",VS_INTERLACEMETHOD_RENDER_BOB,true,false,0,""},
        {"ROT90",VS_INTERLACEMETHOD_NONE,false,true,90,"transpose=1"},
        {"ROT180",VS_INTERLACEMETHOD_NONE,false,true,180,"vflip,hflip"},
        {"ROT270",VS_INTERLACEMETHOD_NONE,false,true,270,"transpose=2"},
        {"ROT45",VS_INTERLACEMETHOD_NONE,false,true,45,""},
        {"ROTFLAG_OFF",VS_INTERLACEMETHOD_NONE,false,false,90,""},
        {"BOTH",VS_INTERLACEMETHOD_DEINTERLACE_HALF,true,true,270,"bwdif=0:-1:1"},
        {"UNKNOWN",VS_INTERLACEMETHOD_VAAPI_MADI,true,false,0,"bwdif=1:-1:1"},
    };
    for(const auto& v:cases) {
        auto settings=s.process.GetVideoSettings();
        settings.m_InterlaceMethod=v.method;
        // Gli altri campi reali restano leggibili e copiati da CVideoSettings.
        settings.m_Orientation=v.deg;
        s.process.SetVideoSettings(settings);
        if(s.process.GetVideoSettings()!=settings)return false;
        s.process.SetVideoInterlaced(v.interlaced);
        if(s.process.GetVideoInterlaced()!=v.interlaced||s.cache.IsVideoInterlaced()!=v.interlaced)return false;
        s.codec.m_interlaced=v.interlaced;
        s.codec.m_iOrientation=v.deg;
        s.codec.SetCodecControl(v.rotate?DVD_CODEC_CTRL_ROTATE:0);
        s.codec.m_filters_next="stale";
        s.codec.SetFilters();
        if(s.codec.m_filters_next!=v.filters)return false;
        const bool has=*v.filters!=0;
        if(s.open(s.codec.m_filters_next,false,AV_PIX_FMT_YUV420P)<0||s.graph_live()!=has||!s.close())return false;
        OSReport("KODI_WIIU_SET_FILTERS_%s selected=%s settings=1 interlaced=%d graph=%d cleanup=1\n",
            v.name,has?v.filters:"empty",v.interlaced?1:0,has?1:0);
    }
    return true;
}
}
int main()
{
    WHBProcInit();
    bool ok=!CServiceBroker::IsLoggingUp();
    if(ok)CServiceBroker::CreateLogging();
    if(ok)ok=CServiceBroker::IsLoggingUp()&&empty_gate();
    if(ok)ok=one_filter("FLIP","vflip,hflip",false,AV_PIX_FMT_YUV420P,KODI_FILTER_W,KODI_FILTER_H,false,1,true);
    if(ok)ok=one_filter("TRANSPOSE","transpose=1",false,AV_PIX_FMT_YUV420P,KODI_FILTER_H,KODI_FILTER_W,false,2,false);
    if(ok)ok=one_filter("NV12","",true,AV_PIX_FMT_NV12,KODI_FILTER_W,KODI_FILTER_H,false,0,false);
    if(ok)ok=one_filter("SCALE","scale=16:12:flags=neighbor",false,AV_PIX_FMT_YUV420P,16,12,true,0,false);
    if(ok)ok=bwdif_filter();
    if(ok)ok=negative_gate();
    if(ok)OSReport("KODI_WIIU_FILTER_CORE_PASS rc=0 (original FilterOpen/FilterProcess, not full GetPicture)\n");
    if(ok)ok=setfilters_gate();
    if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
    spdlog::shutdown();
    if(ok)ok=!CServiceBroker::IsLoggingUp();
    OSReport("KODI_WIIU_SET_FILTERS_%s rc=%d (original SetFilters, not full GetPicture)\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
