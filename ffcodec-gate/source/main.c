/* Gate FFCodec moderno: dati sintetici originali, nessun audio. */
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <libavcodec/avcodec.h>
#include <libavcodec/version.h>
#include <libavutil/opt.h>
#include <libavutil/buffer.h>
#include <libavutil/error.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "fixture_h264.h"

_Static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
static const unsigned offsets[]={0,419,1332,2408,3676,4977,6383,7916,9590};
_Static_assert(sizeof(fixture_h264)==9590,"fixture differente");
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
static int64_t pts_for(unsigned index,unsigned offset)
{
    return index==4 ? AV_NOPTS_VALUE : (int64_t)(offset+index*3600+index*7);
}
static uint32_t token_for(unsigned index,unsigned offset)
{
    return UINT32_C(0xcafe0000)+offset+index;
}
static bool check_frame_crc(const AVFrame *f,unsigned index,unsigned offset,uint32_t *actual)
{
    if(!f || index>=FIXTURE_FRAMES || !f->buf[0] || !f->data[0] ||
       !f->data[1] || f->format!=AV_PIX_FMT_NV12 ||
       f->width!=FIXTURE_WIDTH || f->height!=FIXTURE_HEIGHT ||
       f->linesize[0]<FIXTURE_WIDTH || f->linesize[1]<FIXTURE_WIDTH ||
       f->pts!=pts_for(index,offset) || f->pkt_dts!=pts_for(index,offset) ||
       f->duration!=3600 || !f->opaque_ref || f->opaque_ref->size!=sizeof(uint32_t))
        return false;
    uint32_t token=0;
    memcpy(&token,f->opaque_ref->data,sizeof(token));
    if(token!=token_for(index,offset)) return false;
    uint32_t crc[]={crc_plane(f->data[0],f->linesize[0],FIXTURE_WIDTH,FIXTURE_HEIGHT,1),
                    crc_plane(f->data[1],f->linesize[1],FIXTURE_WIDTH/2,FIXTURE_HEIGHT/2,2),
                    crc_plane(f->data[1]+1,f->linesize[1],FIXTURE_WIDTH/2,FIXTURE_HEIGHT/2,2)};
    for(unsigned p=0;p<3;++p) {
        if(actual) actual[p]=crc[p];
        if(crc[p]!=fixture_crc[index][p]) return false;
    }
    return true;
}
static bool check_frame(const AVFrame *f,unsigned index,unsigned offset)
{
    return check_frame_crc(f,index,offset,NULL);
}
static AVPacket *make_packet(unsigned index,unsigned offset)
{
    AVPacket *pkt=av_packet_alloc();
    if(!pkt) return NULL;
    int len=(int)(offsets[index+1]-offsets[index]);
    if(av_new_packet(pkt,len)<0) {av_packet_free(&pkt);return NULL;}
    memcpy(pkt->data,fixture_h264+offsets[index],(size_t)len);
    pkt->pts=pkt->dts=pts_for(index,offset);
    pkt->duration=3600;
    pkt->flags=AV_PKT_FLAG_KEY;
    pkt->opaque_ref=av_buffer_alloc(sizeof(uint32_t));
    if(!pkt->opaque_ref) {av_packet_free(&pkt);return NULL;}
    uint32_t token=token_for(index,offset);
    memcpy(pkt->opaque_ref->data,&token,sizeof(token));
    return pkt;
}
typedef struct {
    unsigned mode, offset, sent, got, eagain;
    AVFrame *frame,*held;
} Gate;
static int receive(Gate *g,AVCodecContext *ctx)
{
    for(unsigned i=0;i<=FIXTURE_FRAMES;++i) {
        int r=avcodec_receive_frame(ctx,g->frame);
        if(r<0) return r;
        uint32_t actual[3];
        if(!check_frame_crc(g->frame,g->got,g->offset,actual)) {
            OSReport("KODI_WIIU_FFCODEC_BAD_FRAME mode=%u index=%u pts=%lld dts=%lld fmt=%d width=%d height=%d\n",
                g->mode,g->got,(long long)g->frame->pts,(long long)g->frame->pkt_dts,
                g->frame->format,g->frame->width,g->frame->height);
            return AVERROR_INVALIDDATA;
        }
        if(!g->got) {
            g->held=av_frame_clone(g->frame);
            if(!g->held) return AVERROR(ENOMEM);
        }
        OSReport("KODI_WIIU_FFCODEC_FRAME mode=%u index=%u pts=%lld crc=%08x/%08x/%08x metadata=1\n",
            g->mode,g->got,(long long)g->frame->pts,(unsigned)actual[0],
            (unsigned)actual[1],(unsigned)actual[2]);
        ++g->got;
        av_frame_unref(g->frame);
        if(!check_frame(g->held,0,g->offset)) return AVERROR_INVALIDDATA;
    }
    return AVERROR_INVALIDDATA;
}
static int submit(Gate *g,AVCodecContext *ctx,AVPacket *pkt)
{
    for(unsigned i=0;i<=FIXTURE_FRAMES;++i) {
        int ret=avcodec_send_packet(ctx,pkt);
        if(ret!=AVERROR(EAGAIN)) return ret;
        ++g->eagain;
        unsigned before=g->got;
        ret=receive(g,ctx);
        if(ret!=AVERROR(EAGAIN) || g->got==before) return AVERROR_INVALIDDATA;
    }
    return AVERROR_INVALIDDATA;
}
static int run(unsigned mode,const AVCodec *decoder)
{
    Gate g={.mode=mode,.offset=mode?90000:0};
    AVCodecContext *ctx=avcodec_alloc_context3(decoder);
    g.frame=av_frame_alloc();
    int ret=AVERROR(ENOMEM);
    if(!ctx || !g.frame) goto done;
    ctx->pkt_timebase=(AVRational){1,90000};
    ctx->thread_count=1;
    ctx->flags|=AV_CODEC_FLAG_COPY_OPAQUE;
    ret=av_opt_set_int(ctx->priv_data,"wiiu_buffered",mode,0);
    if(ret<0) goto done;
    ret=avcodec_open2(ctx,decoder,NULL);
    if(ret<0)goto done;
    if(mode) {
        // Tre AU prima del seek: ancora nessun output in modalità differita.
        // Flush termina/scarta generazione precedente; nuovi token e metadati.
        for(unsigned i=0;i<3;++i) {
            AVPacket *pkt=make_packet(i,180000);
            if(!pkt){ret=AVERROR(ENOMEM);goto done;}
            ret=avcodec_send_packet(ctx,pkt);
            av_packet_free(&pkt);
            if(ret<0)goto done;
            if(avcodec_receive_frame(ctx,g.frame)!=AVERROR(EAGAIN)) {
                ret=AVERROR_INVALIDDATA;goto done;
            }
        }
        avcodec_flush_buffers(ctx);
        OSReport("KODI_WIIU_FFCODEC_SEEK discarded_packets=3\n");
    }
    // Mandare più packet prima di ricevere: EAGAIN deve essere gestito senza
    // duplicare packet. Dopo i primi tre scaricare a ogni input.
    for(unsigned i=0;i<FIXTURE_FRAMES;++i) {
        AVPacket *pkt=make_packet(i,g.offset);
        if(!pkt){ret=AVERROR(ENOMEM);goto done;}
        ret=submit(&g,ctx,pkt);
        av_packet_free(&pkt);
        if(ret<0)goto done;
        ++g.sent;
        if(i>=2) {
            ret=receive(&g,ctx);
            if(ret!=AVERROR(EAGAIN)) goto done;
        }
    }
    unsigned before=g.got;
    ret=submit(&g,ctx,NULL);
    if(ret<0)goto done;
    ret=receive(&g,ctx);
    if(ret!=AVERROR_EOF || g.sent!=FIXTURE_FRAMES || g.got!=FIXTURE_FRAMES ||
       before!=(mode?3:8) || (!mode && !g.eagain)) {
        ret=AVERROR_INVALIDDATA;goto done;
    }
    OSReport("KODI_WIIU_FFCODEC_DRAIN mode=%u sent=%u before=%u after=%u eagain=%u\n",
        mode,g.sent,before,g.got,g.eagain);
    avcodec_flush_buffers(ctx);
    if(!check_frame(g.held,0,g.offset)){ret=AVERROR_INVALIDDATA;goto done;}
    avcodec_free_context(&ctx);
    if(!check_frame(g.held,0,g.offset)){ret=AVERROR_INVALIDDATA;goto done;}
    OSReport("KODI_WIIU_FFCODEC_HELD mode=%u after_flush=1 after_close=1\n",mode);
    ret=0;
done:
    av_frame_free(&g.frame);
    av_frame_free(&g.held);
    avcodec_free_context(&ctx);
    if(ret<0) OSReport("KODI_WIIU_FFCODEC_ERROR mode=%u code=%d sent=%u got=%u eagain=%u\n",
        mode,ret,g.sent,g.got,g.eagain);
    return ret;
}
int main(void)
{
    WHBProcInit();
    const AVCodec *hw=avcodec_find_decoder_by_name("h264_wiiu");
    const AVCodec *sw=avcodec_find_decoder_by_name("h264");
    bool ok=hw && sw && hw!=sw && avcodec_version()==AV_VERSION_INT(60,3,100);
    OSReport("KODI_WIIU_FFCODEC_ABI ppc32 big_endian version=%u named_both=%u\n",
        avcodec_version(),(unsigned)ok);
    if(ok)ok=run(0,hw)==0;
    if(ok)ok=run(1,hw)==0;
    OSReport("KODI_WIIU_FFCODEC_%s rc=%d (HLE wrapper, not ASIC proof)\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();
    (void)WHBProcIsRunning();
    WHBProcShutdown();
    return ok?0:1;
}
