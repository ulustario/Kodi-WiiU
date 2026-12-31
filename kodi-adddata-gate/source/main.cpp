/* AddData e Reset originali Kodi con decoder/demuxer effettivi. */
#define main KodiPreviousBufferGateMain
#include "../../kodi-buffer-gate/source/main.cpp"
#undef main
#include "kodi_picture_original.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include "adddata_bridge.h"
#include <algorithm>
extern "C" {
#include <libavutil/mathematics.h>
#include <libavutil/mem.h>
#include <libavfilter/buffersink.h>
#include <libavfilter/buffersrc.h>
}
namespace {
void init_add_picture(VideoPicture& p)
{
    p.Reset();
    p.m_originalColorPrimaries=AVCOL_PRI_UNSPECIFIED;
    p.pixelFormat=AV_PIX_FMT_NONE;
    p.displayMetadata={};p.lightMetadata={};
}
constexpr double NOP=static_cast<double>(DVD_NOPTS_VALUE);
struct AddState {
    bool hw;
    CDataCacheCore cache;
    CProcessInfo process;
    CDVDVideoCodecFFmpeg common;
    std::shared_ptr<CVideoBufferPoolFFmpeg> pool;
    AVFrame *frame;
    VideoPicture held;
    double pending_dts=NOP;
    unsigned accepted[2]{},frames[2]{},retries[2]{};
    bool reset_verified=false;
    explicit AddState(bool hardware):hw(hardware),process(&cache),common(process),
        pool(std::make_shared<CVideoBufferPoolFFmpeg>()),frame(av_frame_alloc())
    {
        init_add_picture(held);process.SetVideoDAR(0);
    }
    ~AddState()
    {
        if(common.m_pFilterGraph)common.FilterClose();
        av_frame_free(&frame);
    }
};
bool drop_gate()
{
    CDVDVideoCodecFFmpeg::CDropControl d;
    if(d.m_state!=decltype(d)::INIT||d.m_count||d.m_diffPTS||
       d.m_lastPTS!=AV_NOPTS_VALUE)return false;
    for(int i=0;i<12;++i)d.Process((int64_t)i*40000,false);
    if(d.m_state!=decltype(d)::VALID||d.m_diffPTS!=40000||d.m_count)return false;
    // drop=true non deve perdere l'intervallo stimato su una discontinuita'.
    int64_t pts=11*40000+90000;
    d.Process(pts,true);
    if(d.m_state!=decltype(d)::VALID||d.m_count||d.m_lastPTS!=pts)return false;
    for(unsigned i=0;i<6;++i) {
        pts+=90000;d.Process(pts,false);
    }
    if(d.m_state!=decltype(d)::INIT||d.m_diffPTS||d.m_count||d.m_lastPTS!=pts)return false;
    d.Reset(true);
    if(d.m_lastPTS!=AV_NOPTS_VALUE||d.m_diffPTS||d.m_count)return false;
    for(int i=0;i<12;++i)d.Process((int64_t)i*40000,false);
    d.Reset(false);
    // Reset(false) conserva lo stato VALID e l'intervallo, ma non il lastPTS.
    // Non chiamiamo Process su quello stato sentinel (limite originale).
    if(d.m_state!=decltype(d)::VALID||d.m_diffPTS!=40000||d.m_lastPTS!=AV_NOPTS_VALUE)return false;
    OSReport("KODI_WIIU_ADDDATA_DROPCTRL valid=1 diff=40000 drop_keeps=1 lost=1 reset_true=1 reset_false=1\n");
    return true;
}
bool make_reset_graph(AddState& s)
{
    auto& c=s.common;
    c.m_pFilterGraph=avfilter_graph_alloc();
    if(!c.m_pFilterGraph)return false;
    c.m_pFilterGraph->nb_threads=1;
    const AVFilter *src=avfilter_get_by_name("buffer"),*sink=avfilter_get_by_name("buffersink");
    if(!src||!sink)return false;
    if(avfilter_graph_create_filter(&c.m_pFilterIn,src,"src",
         "video_size=96x48:pix_fmt=yuv420p:time_base=1/25:pixel_aspect=1/1",nullptr,c.m_pFilterGraph)<0||
       avfilter_graph_create_filter(&c.m_pFilterOut,sink,"sink",nullptr,nullptr,c.m_pFilterGraph)<0||
       avfilter_link(c.m_pFilterIn,0,c.m_pFilterOut,0)<0||
       avfilter_graph_config(c.m_pFilterGraph,nullptr)<0)return false;
    c.m_filters="null";
    // Iniezione esplicita di stato da azzerare, non conteggi di drop reali.
    c.m_skippedDeint=2;c.m_droppedFrames=3;c.m_interlaced=true;
    c.m_dropCtrl.Process(0,false);c.m_dropCtrl.Process(40000,false);
    if(c.m_dropCtrl.m_count!=1||c.m_dropCtrl.m_lastPTS!=40000)return false;
    // Un AVFrame reale di lavoro occupato consente di provare av_frame_unref.
    if(s.frame->buf[0]||s.frame->data[0])return false;
    s.frame->format=AV_PIX_FMT_YUV420P;s.frame->width=W;s.frame->height=H;
    return av_frame_get_buffer(s.frame,32)==0&&s.frame->buf[0];
}
int begin_add(void* opaque,AVCodecContext* ctx,const AVCodecParameters* par)
{
    auto& s=*static_cast<AddState*>(opaque);
    if(!ctx||!par||!s.frame)return AVERROR_INVALIDDATA;
    DemuxPacket empty;
    if(!s.common.AddData(empty)||s.common.m_startedInput||s.common.GetConvergeCount()!=0)
        return AVERROR_INVALIDDATA;
    s.common.m_pCodecContext=ctx;s.common.m_pFrame=s.frame;
    s.common.m_hints.colorPrimaries=par->color_primaries;
    s.common.m_hints.colorTransferCharacteristic=par->color_trc;
    s.common.m_hints.colorSpace=par->color_space;s.common.m_hints.colorRange=par->color_range;
    s.common.m_hints.hdrType=StreamHdrType::HDR_TYPE_NONE;
    if(!s.common.AddData(empty)||s.common.m_startedInput||s.common.m_dts!=NOP)
        return AVERROR_INVALIDDATA;
    OSReport("KODI_WIIU_ADDDATA_BEGIN hw=%u null_context=1 null_packet=1\n",(unsigned)s.hw);
    return 0;
}
int receive_add(AddState& s,unsigned gen)
{
    auto& c=s.common;
    for(unsigned attempt=0;attempt<=FIXTURE_FRAMES;++attempt) {
        int ret=avcodec_receive_frame(c.m_pCodecContext,s.frame);
        if(ret<0)return ret;
        unsigned index=s.frames[gen];
        if(index>=FIXTURE_FRAMES||!s.frame->buf[0]||
           s.frame->pts!=(int64_t)index*40000||s.frame->best_effort_timestamp!=(int64_t)index*40000||
           c.m_dts!=s.pending_dts)return AVERROR_INVALIDDATA;
        VideoPicture p;init_add_picture(p);
        if(!c.GetPictureCommon(&p)||p.pts!=index*40000.0||p.dts!=s.pending_dts||
           c.m_dts!=NOP||p.iWidth!=W||p.iHeight!=H||p.iRepeatPicture||
           p.qp_table||p.iFlags) {
            av_freep(&p.qp_table);return AVERROR_INVALIDDATA;
        }
        s.pending_dts=NOP;
        auto* b=static_cast<CVideoBufferFFmpeg*>(s.pool->Get());
        if(!b)return AVERROR(ENOMEM);
        p.videoBuffer=b;
        b->SetRef(s.frame);
        uint32_t crc[3]{};
        if(s.frame->buf[0]||s.frame->data[0]||!check_buffer(b,index,s.hw,crc))
            return AVERROR_INVALIDDATA;
        if(!gen&&!index)s.held.CopyRef(p);
        p.Reset();
        if(!check_buffer(s.held.videoBuffer,0,s.hw)||s.held.pts!=0)return AVERROR_INVALIDDATA;
        ++s.frames[gen];
        OSReport("KODI_WIIU_ADDDATA_FRAME hw=%u gen=%u index=%u pts=%u crc=%08x/%08x/%08x moved=1 dts=1 held=1\n",
            (unsigned)s.hw,gen,index,index*40000,crc[0],crc[1],crc[2]);
    }
    return AVERROR_INVALIDDATA;
}
int packet_add(void* opaque,const AVPacket* pkt,AVRational tb,unsigned gen,unsigned index)
{
    auto& s=*static_cast<AddState*>(opaque);
    auto& c=s.common;
    if(gen>1||index!=s.accepted[gen]||!pkt||!pkt->data)return AVERROR_INVALIDDATA;
    DemuxPacket in;
    in.pData=pkt->data;in.iSize=pkt->size;
    in.pSideData=pkt->side_data;in.iSideDataElems=pkt->side_data_elems;
    in.pts=(double)av_rescale_q(pkt->pts,tb,AVRational{1,AV_TIME_BASE});
    in.dts=(double)av_rescale_q(pkt->dts,tb,AVRational{1,AV_TIME_BASE});
    in.duration=(double)av_rescale_q(pkt->duration,tb,AVRational{1,AV_TIME_BASE});
    in.recoveryPoint=(pkt->flags&AV_PKT_FLAG_KEY)!=0;
    if(in.pts!=index*40000.0||in.dts!=in.pts||(!index&&!in.recoveryPoint))
        return AVERROR_INVALIDDATA;
    bool accepted=false;
    for(unsigned retry=0;retry<4;++retry) {
        bool resetting=gen==1&&index==0&&retry==0;
        unsigned before=c.GetConvergeCount();
        if(resetting) {
            if(!c.m_eof||!c.m_pFilterGraph||!c.m_pFilterIn||!c.m_pFilterOut||
               !s.frame->buf[0]||c.m_decoderPts!=280000.0||!check_buffer(s.held.videoBuffer,0,s.hw))
                return AVERROR_INVALIDDATA;
            before=(unsigned)c.m_pCodecContext->has_b_frames;
        }
        s.pending_dts=in.dts;
        bool sent=c.AddData(in); // il vero corpo originale costruisce AVPacket e invia.
        if(c.m_dts!=s.pending_dts)return AVERROR_INVALIDDATA;
        if(resetting) {
            if(!sent||c.m_eof||c.m_pFilterGraph||c.m_pFilterIn||c.m_pFilterOut||
               !c.m_filters.empty()||c.m_decoderPts!=NOP||c.m_skippedDeint||
               c.m_droppedFrames||c.m_interlaced||s.frame->buf[0]||s.frame->data[0]||
               c.m_dropCtrl.m_lastPTS!=AV_NOPTS_VALUE||c.m_dropCtrl.m_count||c.m_dropCtrl.m_diffPTS)
                return AVERROR_INVALIDDATA;
            s.reset_verified=true;
            OSReport("KODI_WIIU_ADDDATA_RESET hw=%u actual_flush=1 frame_unref=1 graph_freed=1 supplied_counters_reset=1 dropctrl_reset=1 held=1\n",(unsigned)s.hw);
        }
        if(sent) {
            if(c.GetConvergeCount()!=std::min(before+1,300u)||!c.m_startedInput||!c.m_started)
                return AVERROR_INVALIDDATA;
            ++s.accepted[gen];accepted=true;break;
        }
        // In assenza di hardware secondario, false indica EAGAIN o errore
        // alloc (quest'ultimo ha diagnostica CLog esplicita). Il gate richiede
        // progressione reale di receive e retry dello stesso packet; l'oracolo
        // esterno rifiuta il log 'av_packet_alloc failed'.
        if(c.GetConvergeCount()!=before||c.m_pHardware)return AVERROR_INVALIDDATA;
        unsigned old_frames=s.frames[gen];
        int ret=receive_add(s,gen);
        if(ret!=AVERROR(EAGAIN)||s.frames[gen]==old_frames)return AVERROR_INVALIDDATA;
        ++s.retries[gen];
    }
    if(!accepted)return AVERROR_INVALIDDATA;
    // Nel percorso SW riempiamo realmente la coda fino a backpressure.
    // Nel percorso HLE usiamo receive dopo ogni packet come il gate precedente.
    if(s.hw&&receive_add(s,gen)!=AVERROR(EAGAIN))return AVERROR_INVALIDDATA;
    return 0;
}
int finish_add(void* opaque,unsigned gen)
{
    auto& s=*static_cast<AddState*>(opaque);
    auto& c=s.common;
    if(s.accepted[gen]!=FIXTURE_FRAMES||receive_add(s,gen)!=AVERROR(EAGAIN))
        return AVERROR_INVALIDDATA;
    unsigned before=s.frames[gen];
    // Drain FFmpeg diagnostico: non pretendiamo di compilare GetPicture.
    int ret=avcodec_send_packet(c.m_pCodecContext,nullptr);
    if(ret<0)return ret;
    ret=receive_add(s,gen);
    if(ret!=AVERROR_EOF||s.frames[gen]!=FIXTURE_FRAMES||
       before!=(s.hw?3u:(unsigned)FIXTURE_FRAMES)||
       (s.hw?s.retries[gen]!=0:s.retries[gen]==0))
        return AVERROR_INVALIDDATA;
    OSReport("KODI_ADDDATA_TRACE retries hw=%u gen=%u count=%u\n",(unsigned)s.hw,gen,s.retries[gen]);
    OSReport("KODI_WIIU_ADDDATA_DECODE hw=%u gen=%u accepted=8 frames=8 before=%u eagain=%u convergence=1\n",
        (unsigned)s.hw,gen,before,(unsigned)(s.retries[gen]!=0));
    if(!gen) {
        if(!make_reset_graph(s))return AVERROR_INVALIDDATA;
        // GetPicture reale imposterebbe m_eof; qui lo stato viene fornito
        // esplicitamente per esercitare AddData -> Reset originale.
        c.m_eof=true;
    } else {
        c.Reset(); // secondo Reset esplicito, dopo due generazioni vere.
        if(c.m_started||c.m_startedInput||c.m_eof||c.m_decoderPts!=NOP||
           c.GetConvergeCount()!=(unsigned)c.m_pCodecContext->has_b_frames||
           !check_buffer(s.held.videoBuffer,0,s.hw))return AVERROR_INVALIDDATA;
        OSReport("KODI_WIIU_ADDDATA_EXPLICIT_RESET hw=%u started=0 input=0 pts_invalid=1 convergence=1 held=1\n",(unsigned)s.hw);
    }
    return 0;
}
bool add_gate(bool hw)
{
    AddState s(hw);
    std::weak_ptr<IVideoBufferPool> weak=s.pool;
    bool ok=KodiDriveOriginalAddData(hw,&s,begin_add,packet_add,finish_add)==0;
    s.common.m_pCodecContext=nullptr;s.common.m_pFrame=nullptr;
    if(!ok||!s.reset_verified||!check_buffer(s.held.videoBuffer,0,hw))return false;
    OSReport("KODI_WIIU_ADDDATA_SEEK hw=%u packet_preserved=1 avio_seek=1 held_after_close=1\n",(unsigned)hw);
    s.pool.reset();
    if(weak.expired())return false;
    s.held.Reset();
    if(!weak.expired())return false;
    OSReport("KODI_WIIU_ADDDATA_POOL hw=%u weak_alive=1 final_expired=1\n",(unsigned)hw);
    return true;
}
}
int main()
{
    WHBProcInit();
    bool ok=!CServiceBroker::IsLoggingUp();
    if(ok)CServiceBroker::CreateLogging();
    if(ok)ok=CServiceBroker::IsLoggingUp()&&drop_gate();
    if(ok)ok=add_gate(true);
    if(ok)ok=add_gate(false);
    if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
    spdlog::shutdown();
    if(ok)ok=!CServiceBroker::IsLoggingUp();
    OSReport("KODI_WIIU_ADDDATA_%s rc=%d (original AddData/Reset, not full GetPicture)\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
