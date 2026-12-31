/* Conserva il gate VideoPicture precedente, poi prova i controlli reali Kodi. */
#include "previous_picture.inc"
#include "state_bridge.h"

namespace {
bool discard_fields(AVCodecContext* ctx, AVDiscard value)
{
    return ctx->skip_frame==value&&ctx->skip_idct==value&&ctx->skip_loop_filter==value;
}
struct CodecState {
    bool hw;
    CDataCacheCore cache;
    CProcessInfo process;
    CDVDVideoCodecFFmpeg common;
    std::shared_ptr<CVideoBufferPoolFFmpeg> pool;
    unsigned count=0;
    explicit CodecState(bool hardware):hw(hardware),process(&cache),common(process),
        pool(std::make_shared<CVideoBufferPoolFFmpeg>())
    {process.SetVideoDAR(0);}
};
bool codec_stats_negative()
{
    CodecState s(false);
    double pts=0;
    int dropped=0,skipped=0;
    // Test negativo reale: nessun AVCodecContext, nessun AVFrame, nessun HW secondario.
    s.common.SetCodecControl(DVD_CODEC_CTRL_DRAIN);
    VideoPicture p;init_picture(p);
    if(s.common.GetPictureCommon(&p)||s.common.m_codecControlFlags!=DVD_CODEC_CTRL_DRAIN||
       s.common.GetAllowedReferences()!=0||s.common.GetConvergeCount()!=0||
       !s.common.GetCodecStats(pts,dropped,skipped)||pts!=DVD_NOPTS_VALUE||
       dropped!=-1||skipped!=-1)return false;
    // Iniezione esplicita di stato per controllare gli accessor, non conteggi
    // prodotti dalla decodifica o simulazione del player.
    s.common.m_dts=98765;
    s.common.m_droppedFrames=2;s.common.m_skippedDeint=3;s.common.m_iLastKeyframe=300;
    if(!s.common.GetCodecStats(pts,dropped,skipped)||pts!=98765||dropped!=2||skipped!=3||
       s.common.m_droppedFrames||s.common.m_skippedDeint||s.common.GetConvergeCount()!=300)return false;
    if(!s.common.GetCodecStats(pts,dropped,skipped)||pts!=98765||dropped!=-1||skipped!=-1)return false;
    s.common.SetCodecControl(0);
    s.common.m_iLastKeyframe=0;
    if(s.common.m_codecControlFlags||s.common.GetConvergeCount()!=0)return false;
    OSReport("KODI_WIIU_CODEC_STATE_NEGATIVE null_context=1 null_frame=1 nop_pts=1 dts_fallback=1 supplied_counters=1 counter_reset=1 converge_accessor=1 no_secondary_hw=1\n");
    return true;
}
int state_sink(void* opaque,AVCodecContext* ctx,const AVCodecParameters* par,
              AVFrame* frame,unsigned index,int64_t pending_dts)
{
    auto& s=*static_cast<CodecState*>(opaque);
    if(!ctx||!frame||!frame->buf[0]||!par||index!=s.count||!discard_fields(ctx,AVDISCARD_DEFAULT))
        return AVERROR_INVALIDDATA;
    auto& c=s.common;
    c.m_pCodecContext=ctx;c.m_pFrame=frame;
    c.m_hints.colorPrimaries=par->color_primaries;
    c.m_hints.colorTransferCharacteristic=par->color_trc;
    c.m_hints.colorSpace=par->color_space;c.m_hints.colorRange=par->color_range;
    c.m_hints.hdrType=StreamHdrType::HDR_TYPE_NONE;
    c.m_dts=pending_dts==AV_NOPTS_VALUE?static_cast<double>(DVD_NOPTS_VALUE):static_cast<double>(pending_dts);
    // I tre campi sono del decoder FFmpeg effettivo, non una struttura simulata.
    c.SetCodecControl(DVD_CODEC_CTRL_DROP_ANY|DVD_CODEC_CTRL_HURRY);
    if(!discard_fields(ctx,AVDISCARD_NONREF)||c.m_requestSkipDeint||
        c.m_codecControlFlags!=(DVD_CODEC_CTRL_DROP_ANY|DVD_CODEC_CTRL_HURRY))
        return AVERROR_INVALIDDATA;
    // Ripristina prima che il bridge invii il prossimo packet: questo test non
    // sostiene che frame non-reference siano stati effettivamente scartati.
    c.SetCodecControl(DVD_CODEC_CTRL_DROP|DVD_CODEC_CTRL_HURRY);
    if(!discard_fields(ctx,AVDISCARD_DEFAULT)||c.m_requestSkipDeint||
        c.GetAllowedReferences()!=0)return AVERROR_INVALIDDATA;
    // Richiesta di deinterlace fornita dal gate per provare il consumatore
    // originale e il contatore reale; nessun IHardwareDecoder inventato.
    c.m_requestSkipDeint=true;
    VideoPicture p;init_picture(p);
    if(!c.GetPictureCommon(&p)||p.pts!=index*40000.0||p.iFlags!=
       (DVP_FLAG_DROPPED|DVD_CODEC_CTRL_DROP|DVD_CODEC_CTRL_HURRY|DVD_CODEC_CTRL_SKIPDEINT)||
       c.m_requestSkipDeint||c.m_skippedDeint!=1||p.qp_table) {
        av_freep(&p.qp_table);return AVERROR_INVALIDDATA;
    }
    double pts=0;int dropped=0,skipped=0;
    if(!c.GetCodecStats(pts,dropped,skipped)||pts!=p.pts||dropped!=-1||skipped!=1||
       c.m_skippedDeint||c.m_droppedFrames)return AVERROR_INVALIDDATA;
    c.SetCodecControl(0);
    if(!discard_fields(ctx,AVDISCARD_DEFAULT)||c.m_codecControlFlags||c.m_requestSkipDeint||
       !c.GetCodecStats(pts,dropped,skipped)||pts!=p.pts||dropped!=-1||skipped!=-1)
        return AVERROR_INVALIDDATA;
    auto* buffer=static_cast<CVideoBufferFFmpeg*>(s.pool->Get());
    if(!buffer)return AVERROR(ENOMEM);
    p.videoBuffer=buffer;
    buffer->SetRef(frame);
    uint32_t crc[3]{};
    if(frame->buf[0]||frame->data[0]||frame->opaque_ref||!check_buffer(buffer,index,s.hw,crc))
        return AVERROR_INVALIDDATA;
    p.Reset();
    ++s.count;
    OSReport("KODI_WIIU_CODEC_STATE_FRAME hw=%u index=%u pts=%lld crc=%08x/%08x/%08x discard=1 restore=1 skip_count=1 reset=1 drop_flag=1 moved=1\n",
        (unsigned)s.hw,index,(long long)pts,crc[0],crc[1],crc[2]);
    return 0;
}
bool state_decode(bool hw)
{
    CodecState s(hw);
    bool ok=KodiDecodeToState(hw,state_sink,&s)==0&&s.count==FIXTURE_FRAMES;
    s.common.m_pCodecContext=nullptr;s.common.m_pFrame=nullptr;
    if(ok)OSReport("KODI_WIIU_CODEC_STATE_AFTER hw=%u frames=8 control_restored=1 no_secondary_hw=1\n",(unsigned)hw);
    return ok;
}
}
int main()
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
    if(ok)ok=codec_stats_negative();
    if(ok)ok=state_decode(true);
    if(ok)ok=state_decode(false);
    OSReport("KODI_WIIU_CODEC_STATE_%s rc=%d (bounded original controls, not AddData/GetPicture)\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
