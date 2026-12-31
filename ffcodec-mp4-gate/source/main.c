/* FFmpeg6 MOV/MP4 reale, AVIO memoria locale e due decoder. Nessun audio. */
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <libavformat/avformat.h>
#include <libavformat/avio.h>
#include <libavcodec/avcodec.h>
#include <libavutil/opt.h>
#include <libavutil/mem.h>
#include <libavutil/buffer.h>
#include <libavutil/error.h>
#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include "fixture_mp4.h"
#include "avcc_fixture.h"

_Static_assert(sizeof(void*)==4,"PPC32");
_Static_assert(sizeof(fixture_mp4)==10061,"fixture MP4 differente");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
enum { TICKS=3600, SEEK_INDEX=3, IO_BUFFER=512 };
typedef struct {
    size_t pos;
    unsigned reads,seeks,size_queries;
} MemIO;
static int read_packet(void *opaque,uint8_t *buf,int size)
{
    MemIO *io=opaque;
    if(size<=0)return AVERROR(EINVAL);
    if(io->pos>=sizeof(fixture_mp4))return AVERROR_EOF;
    size_t n=(size_t)size;
    if(n>sizeof(fixture_mp4)-io->pos)n=sizeof(fixture_mp4)-io->pos;
    memcpy(buf,fixture_mp4+io->pos,n);
    io->pos+=n;++io->reads;
    return (int)n;
}
static int64_t seek_packet(void *opaque,int64_t offset,int whence)
{
    MemIO *io=opaque;
    whence&=~AVSEEK_FORCE;
    if(whence==AVSEEK_SIZE){++io->size_queries;return sizeof(fixture_mp4);}
    int64_t base=0;
    if(whence==SEEK_CUR)base=(int64_t)io->pos;
    else if(whence==SEEK_END)base=sizeof(fixture_mp4);
    else if(whence!=SEEK_SET)return AVERROR(EINVAL);
    if(offset< -base || offset>(int64_t)sizeof(fixture_mp4)-base)return AVERROR(EINVAL);
    io->pos=(size_t)(base+offset);++io->seeks;
    return (int64_t)io->pos;
}
static uint32_t token_for(unsigned index,unsigned generation)
{
    return UINT32_C(0xface0000)+100*generation+index;
}
static bool verify_packet(const AVPacket *p,unsigned index)
{
    uint8_t want[AVCC_PACKET_CAP];
    size_t n=make_avcc_au(index,want,sizeof(want));
    return index<FIXTURE_FRAMES && n && n==mp4_sample_sizes[index] &&
        p->stream_index==0 && p->size==(int)n && p->pts==(int64_t)index*TICKS &&
        p->dts==(int64_t)index*TICKS && p->duration==TICKS &&
        (p->flags&AV_PKT_FLAG_KEY) && !memcmp(p->data,want,n);
}
static uint32_t crc_plane(const uint8_t *p,int stride,unsigned w,unsigned h,unsigned step)
{
    uint32_t crc=UINT32_C(0xffffffff);
    for(unsigned y=0;y<h;++y) {
        for(unsigned x=0;x<w;++x) {
            crc^=p[x*step];
            for(unsigned bit=0;bit<8;++bit)
                crc=(crc>>1)^((crc&1)?UINT32_C(0xedb88320):0);
        }
        p+=stride;
    }
    return crc^UINT32_C(0xffffffff);
}
static bool verify_frame(const AVFrame *f,unsigned index,unsigned generation,
                         bool hw,uint32_t *actual)
{
    uint32_t token=0;
    if(!f || index>=FIXTURE_FRAMES || !f->buf[0] || !f->data[0] || !f->data[1] ||
       f->format!=(hw?AV_PIX_FMT_NV12:AV_PIX_FMT_YUV420P) ||
       f->width!=FIXTURE_WIDTH || f->height!=FIXTURE_HEIGHT ||
       f->linesize[0]<FIXTURE_WIDTH || f->pts!=(int64_t)index*TICKS ||
       f->duration!=TICKS || !f->opaque_ref || f->opaque_ref->size!=sizeof(token))
        return false;
    if(hw && f->pkt_dts!=(int64_t)index*TICKS)return false;
    memcpy(&token,f->opaque_ref->data,sizeof(token));
    if(token!=token_for(index,generation))return false;
    if(hw && f->linesize[1]<FIXTURE_WIDTH)return false;
    if(!hw && (!f->data[2] || f->linesize[1]<FIXTURE_WIDTH/2 ||
               f->linesize[2]<FIXTURE_WIDTH/2))return false;
    uint32_t crc[3];
    crc[0]=crc_plane(f->data[0],f->linesize[0],FIXTURE_WIDTH,FIXTURE_HEIGHT,1);
    crc[1]=crc_plane(f->data[1],f->linesize[1],FIXTURE_WIDTH/2,FIXTURE_HEIGHT/2,hw?2:1);
    crc[2]=crc_plane(hw?f->data[1]+1:f->data[2],
                    hw?f->linesize[1]:f->linesize[2],
                    FIXTURE_WIDTH/2,FIXTURE_HEIGHT/2,hw?2:1);
    for(unsigned i=0;i<3;++i) {
        if(actual)actual[i]=crc[i];
        if(crc[i]!=fixture_crc[index][i])return false;
    }
    return true;
}
typedef struct {
    bool hw;
    unsigned generation,start,sent,got;
    AVFrame *frame,*held;
} DecodeGate;
static int receive(DecodeGate *g,AVCodecContext *ctx)
{
    for(unsigned i=0;i<=FIXTURE_FRAMES;++i) {
        int ret=avcodec_receive_frame(ctx,g->frame);
        if(ret<0)return ret;
        unsigned index=g->start+g->got;
        uint32_t crc[3];
        if(!verify_frame(g->frame,index,g->generation,g->hw,crc)) {
            OSReport("KODI_WIIU_MP4_BAD_FRAME hw=%u gen=%u index=%u pts=%lld duration=%lld fmt=%d\n",
                (unsigned)g->hw,g->generation,index,(long long)g->frame->pts,
                (long long)g->frame->duration,g->frame->format);
            return AVERROR_INVALIDDATA;
        }
        if(!g->held) {
            if(g->generation || g->got)return AVERROR_INVALIDDATA;
            g->held=av_frame_clone(g->frame);
            if(!g->held)return AVERROR(ENOMEM);
        }
        OSReport("KODI_WIIU_MP4_FRAME hw=%u gen=%u index=%u pts=%lld crc=%08x/%08x/%08x metadata=1\n",
            (unsigned)g->hw,g->generation,index,(long long)g->frame->pts,
            (unsigned)crc[0],(unsigned)crc[1],(unsigned)crc[2]);
        ++g->got;
        av_frame_unref(g->frame);
        if(!verify_frame(g->held,0,0,g->hw,NULL))return AVERROR_INVALIDDATA;
    }
    return AVERROR_INVALIDDATA;
}
static int send(DecodeGate *g,AVCodecContext *ctx,AVPacket *p)
{
    for(unsigned i=0;i<=FIXTURE_FRAMES;++i) {
        int ret=avcodec_send_packet(ctx,p);
        if(ret!=AVERROR(EAGAIN))return ret;
        unsigned before=g->got;
        ret=receive(g,ctx);
        if(ret!=AVERROR(EAGAIN) || g->got==before)return AVERROR_INVALIDDATA;
    }
    return AVERROR_INVALIDDATA;
}
static int decode_range(DecodeGate *g,AVFormatContext *fmt,AVCodecContext *ctx)
{
    AVPacket *pkt=av_packet_alloc();
    if(!pkt)return AVERROR(ENOMEM);
    int ret=0;
    const unsigned expect=FIXTURE_FRAMES-g->start;
    while((ret=av_read_frame(fmt,pkt))>=0) {
        unsigned index=g->start+g->sent;
        if(!verify_packet(pkt,index)) {
            OSReport("KODI_WIIU_MP4_BAD_PACKET hw=%u gen=%u index=%u size=%d pts=%lld dts=%lld duration=%lld\n",
                (unsigned)g->hw,g->generation,index,pkt->size,(long long)pkt->pts,
                (long long)pkt->dts,(long long)pkt->duration);
            ret=AVERROR_INVALIDDATA;goto done;
        }
        OSReport("KODI_WIIU_MP4_PACKET hw=%u gen=%u index=%u pts=%lld size=%d bytes=1\n",
            (unsigned)g->hw,g->generation,index,(long long)pkt->pts,pkt->size);
        // Il demux non inventa opaque_ref; lo appone il caller per verificare
        // il corretto matching del pacchetto attraverso il wrapper.
        av_buffer_unref(&pkt->opaque_ref);
        pkt->opaque_ref=av_buffer_alloc(sizeof(uint32_t));
        if(!pkt->opaque_ref){ret=AVERROR(ENOMEM);goto done;}
        uint32_t token=token_for(index,g->generation);
        memcpy(pkt->opaque_ref->data,&token,sizeof(token));
        ret=send(g,ctx,pkt);
        av_packet_unref(pkt);
        if(ret<0)goto done;
        ++g->sent;
        ret=receive(g,ctx);
        if(ret!=AVERROR(EAGAIN))goto done;
    }
    if(ret!=AVERROR_EOF || g->sent!=expect){ret=AVERROR_INVALIDDATA;goto done;}
    unsigned before=g->got;
    ret=send(g,ctx,NULL);
    if(ret<0)goto done;
    ret=receive(g,ctx);
    if(ret!=AVERROR_EOF || g->got!=expect ||
       (g->hw && before!=(expect>5?expect-5:0))) {
        ret=AVERROR_INVALIDDATA;goto done;
    }
    OSReport("KODI_WIIU_MP4_DRAIN hw=%u gen=%u sent=%u before=%u after=%u\n",
        (unsigned)g->hw,g->generation,g->sent,before,g->got);
    ret=0;
done:
    av_packet_free(&pkt);
    return ret;
}
static int run(bool hw)
{
    MemIO io={0};
    AVFormatContext *fmt=avformat_alloc_context();
    AVCodecContext *ctx=NULL;
    AVIOContext *pb=NULL;
    bool opened=false;
    uint8_t *buf=av_malloc(IO_BUFFER);
    DecodeGate g={.hw=hw,.frame=av_frame_alloc()};
    int ret=AVERROR(ENOMEM);
    if(!fmt || !buf || !g.frame)goto done;
    pb=avio_alloc_context(buf,IO_BUFFER,0,&io,read_packet,NULL,seek_packet);
    if(!pb)goto done;
    buf=NULL; // AVIO ora possiede la memoria, può sostituirla.
    fmt->pb=pb;
    fmt->flags|=AVFMT_FLAG_CUSTOM_IO;
    const AVInputFormat *mov=av_find_input_format("mov");
    if(!mov){ret=AVERROR_DEMUXER_NOT_FOUND;goto done;}
    ret=avformat_open_input(&fmt,NULL,mov,NULL);
    if(ret<0)goto done;
    opened=true;
    ret=avformat_find_stream_info(fmt,NULL);
    if(ret<0)goto done;
    uint8_t avcc[AVCC_CONFIG_CAP];
    size_t config_size=make_avcc_config(avcc,sizeof(avcc));
    if(fmt->nb_streams!=1){ret=AVERROR_INVALIDDATA;goto done;}
    AVStream *stream=fmt->streams[0];
    const AVCodecParameters *par=stream->codecpar;
    if(par->codec_type!=AVMEDIA_TYPE_VIDEO || par->codec_id!=AV_CODEC_ID_H264 ||
       par->width!=FIXTURE_WIDTH || par->height!=FIXTURE_HEIGHT ||
       stream->time_base.num!=1 || stream->time_base.den!=90000 ||
       stream->nb_frames!=FIXTURE_FRAMES || stream->duration!=FIXTURE_FRAMES*TICKS ||
       par->extradata_size!=(int)config_size || !par->extradata ||
       memcmp(par->extradata,avcc,config_size)) {
        ret=AVERROR_INVALIDDATA;goto done;
    }
    OSReport("KODI_WIIU_MP4_STREAM hw=%u frames=%lld timebase=%d/%d duration=%lld extradata=%d\n",
        (unsigned)hw,(long long)stream->nb_frames,stream->time_base.num,stream->time_base.den,
        (long long)stream->duration,par->extradata_size);
    const AVCodec *codec=avcodec_find_decoder_by_name(hw?"h264_wiiu":"h264");
    if(!codec){ret=AVERROR_DECODER_NOT_FOUND;goto done;}
    ctx=avcodec_alloc_context3(codec);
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
    ret=avcodec_open2(ctx,codec,NULL);
    if(ret<0)goto done;
    ret=decode_range(&g,fmt,ctx);
    if(ret<0)goto done;
    avcodec_flush_buffers(ctx);
    unsigned before=io.seeks;
    ret=av_seek_frame(fmt,0,SEEK_INDEX*TICKS,AVSEEK_FLAG_BACKWARD);
    if(ret<0 || !verify_frame(g.held,0,0,hw,NULL)) {
        ret=AVERROR_INVALIDDATA;goto done;
    }
    OSReport("KODI_WIIU_MP4_SEEK_REQUEST hw=%u index=%u pts=%u\n",
        (unsigned)hw,SEEK_INDEX,SEEK_INDEX*TICKS);
    g.generation=1;g.start=SEEK_INDEX;g.sent=g.got=0;
    ret=decode_range(&g,fmt,ctx);
    if(ret<0)goto done;
    // mov_read_seek aggiorna gli indici: il vero seek AVIO può avvenire
    // al successivo mov_read_packet, quindi verificarlo solo dopo il decode.
    if(io.seeks<=before){ret=AVERROR_INVALIDDATA;goto done;}
    OSReport("KODI_WIIU_MP4_SEEK_OK hw=%u avio_seek=1\n",(unsigned)hw);
    avcodec_flush_buffers(ctx);
    avcodec_free_context(&ctx);
    avformat_close_input(&fmt);
    if(!verify_frame(g.held,0,0,hw,NULL) || !io.reads || !io.seeks || !io.size_queries) {
        ret=AVERROR_INVALIDDATA;goto done;
    }
    OSReport("KODI_WIIU_MP4_HELD hw=%u after_seek=1 after_close=1 io_reads=%u io_seeks=%u io_size=%u\n",
        (unsigned)hw,io.reads,io.seeks,io.size_queries);
    ret=0;
done:
    av_frame_free(&g.frame);
    av_frame_free(&g.held);
    avcodec_free_context(&ctx);
    if(fmt) {
        if(opened)avformat_close_input(&fmt);
        else avformat_free_context(fmt);
    }
    if(pb){av_freep(&pb->buffer);avio_context_free(&pb);}
    av_free(buf);
    if(ret<0)OSReport("KODI_WIIU_MP4_ERROR hw=%u gen=%u rc=%d sent=%u got=%u\n",
        (unsigned)hw,g.generation,ret,g.sent,g.got);
    return ret;
}
int main(void)
{
    WHBProcInit();
    int ret=run(true);
    if(!ret)ret=run(false);
    OSReport("KODI_WIIU_MP4_%s rc=%d (local demux HLE and software, not ASIC)\n",
        !ret?"PASS":"FAIL",!ret?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ret?1:0;
}
