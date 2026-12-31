/* Riusa gli helper C esatti del gate MP4 già verificato, senza
 * modificare quello precedente. Main precedente non è entry point qui.
 */
#define main KodiPreviousMp4GateMain
#include "../../ffcodec-mp4-gate/source/main.c"
#undef main
#include "decode_bridge.h"

static int pool_receive(AVCodecContext *ctx,AVFrame *f,bool hw,
                        unsigned *got,KodiBufferSink callback,void *opaque)
{
    for(unsigned n=0;n<=FIXTURE_FRAMES;++n) {
        OSReport("KODI_BUFFER_TRACE receive hw=%u got=%u\n",(unsigned)hw,*got);
        int r=avcodec_receive_frame(ctx,f);
        OSReport("KODI_BUFFER_TRACE receive_done hw=%u got=%u rc=%d\n",(unsigned)hw,*got,r);
        if(r<0)return r;
        // Controllo effettivo del medesimo oracle demux/codec prima del move.
        if(!verify_frame(f,*got,0,hw,NULL))return AVERROR_INVALIDDATA;
        r=callback(opaque,f,*got);
        if(r<0)return r;
        // SetRef originale deve avere trasferito il riferimento, non copiato
        // soltanto i puntatori (l'AVFrame di lavoro resta vuoto).
        if(f->buf[0] || f->data[0] || f->opaque_ref)return AVERROR_INVALIDDATA;
        ++*got;
    }
    return AVERROR_INVALIDDATA;
}

int KodiDecodeToPool(bool hw,KodiBufferSink callback,void *opaque)
{
    OSReport("KODI_BUFFER_TRACE bridge_alloc hw=%u\n",(unsigned)hw);
    MemIO io={0};
    AVFormatContext *fmt=avformat_alloc_context();
    AVCodecContext *ctx=NULL;
    AVIOContext *pb=NULL;
    AVPacket *pkt=av_packet_alloc();
    AVFrame *f=av_frame_alloc();
    uint8_t *buf=av_malloc(IO_BUFFER);
    bool opened=false;
    unsigned sent=0,got=0;
    int ret=AVERROR(ENOMEM);
    OSReport("KODI_BUFFER_TRACE bridge_alloc_done hw=%u\n",(unsigned)hw);
    if(!fmt || !pkt || !f || !buf || !callback)goto done;
    pb=avio_alloc_context(buf,IO_BUFFER,0,&io,read_packet,NULL,seek_packet);
    if(!pb)goto done;
    buf=NULL;
    fmt->pb=pb;
    fmt->flags|=AVFMT_FLAG_CUSTOM_IO;
    const AVInputFormat *mov=av_find_input_format("mov");
    if(!mov){ret=AVERROR_DEMUXER_NOT_FOUND;goto done;}
    OSReport("KODI_BUFFER_TRACE open_input hw=%u\n",(unsigned)hw);
    ret=avformat_open_input(&fmt,NULL,mov,NULL);
    OSReport("KODI_BUFFER_TRACE open_input_done hw=%u rc=%d\n",(unsigned)hw,ret);
    if(ret<0)goto done;
    opened=true;
    OSReport("KODI_BUFFER_TRACE stream_info hw=%u\n",(unsigned)hw);
    ret=avformat_find_stream_info(fmt,NULL);
    OSReport("KODI_BUFFER_TRACE stream_info_done hw=%u rc=%d\n",(unsigned)hw,ret);
    if(ret<0)goto done;
    uint8_t config[AVCC_CONFIG_CAP];
    size_t config_size=make_avcc_config(config,sizeof(config));
    if(fmt->nb_streams!=1){ret=AVERROR_INVALIDDATA;goto done;}
    AVStream *stream=fmt->streams[0];
    const AVCodecParameters *par=stream->codecpar;
    if(par->codec_type!=AVMEDIA_TYPE_VIDEO || par->codec_id!=AV_CODEC_ID_H264 ||
       par->width!=FIXTURE_WIDTH || par->height!=FIXTURE_HEIGHT ||
       stream->time_base.num!=1 || stream->time_base.den!=90000 ||
       stream->nb_frames!=FIXTURE_FRAMES || stream->duration!=FIXTURE_FRAMES*TICKS ||
       par->extradata_size!=(int)config_size || !par->extradata ||
       memcmp(par->extradata,config,config_size)) {
        ret=AVERROR_INVALIDDATA;goto done;
    }
    const AVCodec *codec=avcodec_find_decoder_by_name(hw?"h264_wiiu":"h264");
    if(!codec){ret=AVERROR_DECODER_NOT_FOUND;goto done;}
    OSReport("KODI_BUFFER_TRACE codec_alloc hw=%u\n",(unsigned)hw);
    ctx=avcodec_alloc_context3(codec);
    OSReport("KODI_BUFFER_TRACE codec_alloc_done hw=%u\n",(unsigned)hw);
    if(!ctx){ret=AVERROR(ENOMEM);goto done;}
    ret=avcodec_parameters_to_context(ctx,par);
    if(ret<0)goto done;
    ctx->pkt_timebase=stream->time_base;
    ctx->thread_count=1;
    ctx->flags|=AV_CODEC_FLAG_COPY_OPAQUE;
    if(hw) {
        ret=av_opt_set_int(ctx->priv_data,"wiiu_buffered",1,0);
        if(ret<0)goto done;
    }
    OSReport("KODI_BUFFER_TRACE codec_open hw=%u\n",(unsigned)hw);
    ret=avcodec_open2(ctx,codec,NULL);
    OSReport("KODI_BUFFER_TRACE codec_open_done hw=%u rc=%d\n",(unsigned)hw,ret);
    if(ret<0)goto done;
    while((ret=av_read_frame(fmt,pkt))>=0) {
        OSReport("KODI_BUFFER_TRACE packet_read hw=%u index=%u\n",(unsigned)hw,sent);
        if(!verify_packet(pkt,sent)){ret=AVERROR_INVALIDDATA;goto done;}
        av_buffer_unref(&pkt->opaque_ref);
        pkt->opaque_ref=av_buffer_alloc(sizeof(uint32_t));
        if(!pkt->opaque_ref){ret=AVERROR(ENOMEM);goto done;}
        uint32_t token=token_for(sent,0);
        memcpy(pkt->opaque_ref->data,&token,sizeof(token));
        // Receive dopo ciascun packet: il ring HLE dimostrato non si satura.
        OSReport("KODI_BUFFER_TRACE send hw=%u index=%u\n",(unsigned)hw,sent);
        ret=avcodec_send_packet(ctx,pkt);
        OSReport("KODI_BUFFER_TRACE send_done hw=%u index=%u rc=%d\n",(unsigned)hw,sent,ret);
        av_packet_unref(pkt);
        if(ret<0)goto done;
        ++sent;
        ret=pool_receive(ctx,f,hw,&got,callback,opaque);
        if(ret!=AVERROR(EAGAIN))goto done;
    }
    if(ret!=AVERROR_EOF || sent!=FIXTURE_FRAMES){ret=AVERROR_INVALIDDATA;goto done;}
    unsigned before=got;
    ret=avcodec_send_packet(ctx,NULL);
    if(ret<0)goto done;
    ret=pool_receive(ctx,f,hw,&got,callback,opaque);
    if(ret!=AVERROR_EOF || got!=FIXTURE_FRAMES || (hw && before!=3)){
        ret=AVERROR_INVALIDDATA;goto done;
    }
    OSReport("KODI_WIIU_BUFFER_DECODE hw=%u sent=%u before=%u after=%u\n",
        (unsigned)hw,sent,before,got);
    ret=0;
done:
    OSReport("KODI_BUFFER_TRACE cleanup hw=%u rc=%d\n",(unsigned)hw,ret);
    av_frame_free(&f);
    av_packet_free(&pkt);
    avcodec_free_context(&ctx);
    if(fmt) {
        if(opened)avformat_close_input(&fmt);
        else avformat_free_context(fmt);
    }
    if(pb){av_freep(&pb->buffer);avio_context_free(&pb);}
    av_free(buf);
    OSReport("KODI_BUFFER_TRACE cleanup_done hw=%u rc=%d\n",(unsigned)hw,ret);
    if(ret<0)OSReport("KODI_WIIU_BUFFER_DECODE_ERROR hw=%u rc=%d sent=%u got=%u\n",
        (unsigned)hw,ret,sent,got);
    return ret;
}
