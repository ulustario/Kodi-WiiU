/* Demux locale effettivo: nessun send del packet in questo bridge.
 * Il callback C++ chiama il metodo Kodi AddData originale. */
#define main KodiAddDataPreviousMp4GateMain
#include "../../ffcodec-mp4-gate/source/main.c"
#undef main
#include "adddata_bridge.h"
int KodiDriveOriginalAddData(bool hw,void* opaque,KodiAddBegin begin,KodiAddPacket packet,KodiAddFinish finish)
{
    MemIO io={0};
    AVFormatContext *fmt=avformat_alloc_context();
    AVCodecContext *ctx=NULL;
    AVIOContext *pb=NULL;
    AVPacket *pkt=av_packet_alloc();
    uint8_t *buf=av_malloc(IO_BUFFER);
    bool opened=false;
    int ret=AVERROR(ENOMEM);
    unsigned seek_before=0;
    if(!fmt||!pkt||!buf||!begin||!packet||!finish)goto done;
    pb=avio_alloc_context(buf,IO_BUFFER,0,&io,read_packet,NULL,seek_packet);
    if(!pb)goto done;
    buf=NULL;
    fmt->pb=pb;
    fmt->flags|=AVFMT_FLAG_CUSTOM_IO;
    const AVInputFormat *mov=av_find_input_format("mov");
    if(!mov){ret=AVERROR_DEMUXER_NOT_FOUND;goto done;}
    ret=avformat_open_input(&fmt,NULL,mov,NULL);
    if(ret<0)goto done;
    opened=true;
    ret=avformat_find_stream_info(fmt,NULL);
    if(ret<0)goto done;
    if(fmt->nb_streams!=1){ret=AVERROR_INVALIDDATA;goto done;}
    AVStream *stream=fmt->streams[0];
    const AVCodecParameters *par=stream->codecpar;
    uint8_t config[AVCC_CONFIG_CAP];
    size_t config_size=make_avcc_config(config,sizeof(config));
    if(par->codec_type!=AVMEDIA_TYPE_VIDEO||par->codec_id!=AV_CODEC_ID_H264||
       par->width!=FIXTURE_WIDTH||par->height!=FIXTURE_HEIGHT||
       stream->time_base.num!=1||stream->time_base.den!=90000||
       stream->nb_frames!=FIXTURE_FRAMES||stream->duration!=FIXTURE_FRAMES*TICKS||
       par->extradata_size!=(int)config_size||!par->extradata||
       memcmp(par->extradata,config,config_size)) {
        ret=AVERROR_INVALIDDATA;goto done;
    }
    const AVCodec *codec=avcodec_find_decoder_by_name(hw?"h264_wiiu":"h264");
    if(!codec){ret=AVERROR_DECODER_NOT_FOUND;goto done;}
    ctx=avcodec_alloc_context3(codec);
    if(!ctx){ret=AVERROR(ENOMEM);goto done;}
    ret=avcodec_parameters_to_context(ctx,par);
    if(ret<0)goto done;
    ctx->pkt_timebase=(AVRational){1,AV_TIME_BASE};
    ctx->thread_count=1;
    // AddData originale non trasferisce duration/opaque_ref: non li inventiamo.
    if(hw) {
        ret=av_opt_set_int(ctx->priv_data,"wiiu_buffered",1,0);
        if(ret<0)goto done;
    }
    ret=avcodec_open2(ctx,codec,NULL);
    if(ret<0)goto done;
    ret=begin(opaque,ctx,par);
    if(ret<0)goto done;
    for(unsigned gen=0;gen<2;++gen) {
        if(gen) {
            seek_before=io.seeks;
            // Solo il demuxer viene riposizionato. AddData originale vedrà
            // m_eof e chiamerà Reset sullo stesso AVCodecContext.
            ret=av_seek_frame(fmt,0,0,AVSEEK_FLAG_BACKWARD);
            if(ret<0)goto done;
        }
        unsigned index=0;
        while((ret=av_read_frame(fmt,pkt))>=0) {
            if(!verify_packet(pkt,index)){ret=AVERROR_INVALIDDATA;goto done;}
            uint8_t *original_data=pkt->data;
            AVPacketSideData *original_side=pkt->side_data;
            int side_elems=pkt->side_data_elems;
            ret=packet(opaque,pkt,stream->time_base,gen,index);
            if(ret<0)goto done;
            // Il DemuxPacket preso in prestito non deve essere liberato o
            // mutato da AddData. Il driver mantiene l'unico owner del packet.
            if(pkt->data!=original_data||pkt->side_data!=original_side||
                pkt->side_data_elems!=side_elems||!verify_packet(pkt,index)){
                ret=AVERROR_INVALIDDATA;goto done;
            }
            av_packet_unref(pkt);
            ++index;
        }
        if(ret!=AVERROR_EOF||index!=FIXTURE_FRAMES){ret=AVERROR_INVALIDDATA;goto done;}
        ret=finish(opaque,gen);
        if(ret<0)goto done;
    }
    if(!io.reads||io.seeks<=seek_before){ret=AVERROR_INVALIDDATA;goto done;}
    ret=0;
done:
    av_packet_free(&pkt);
    avcodec_free_context(&ctx);
    if(fmt) {
        if(opened)avformat_close_input(&fmt);
        else avformat_free_context(fmt);
    }
    if(pb){av_freep(&pb->buffer);avio_context_free(&pb);}
    av_free(buf);
    if(ret<0)OSReport("KODI_ADDDATA_TRACE bridge_failed hw=%u rc=%d\n",(unsigned)hw,ret);
    return ret;
}
