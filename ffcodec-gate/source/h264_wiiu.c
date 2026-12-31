/*
 * Decoder H264 Wii U, gate di integrazione FFmpeg 6.0.1.
 * SPDX-License-Identifier: LGPL-2.1-or-later
 * Implementazione originale per Kodi-WiiU. Solo il profilo/risoluzione
 * della fixture è inizialmente abilitato; non è un driver ASIC collaudato.
 */
#include "codec_internal.h"
#include "decode.h"
#include "libavutil/opt.h"
#include "libavutil/version.h"
#include "libavutil/mem.h"
#include "libavutil/imgutils.h"
#include "libavutil/error.h"
#include <coreinit/cache.h>
#include <coreinit/mutex.h>
#include <h264.h>
#include <malloc.h>
#include <stdlib.h>
#include <stddef.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include "wiiu_annexb_sps.h"

enum { WIDTH=96, HEIGHT=48, PITCH=256, MAX_HEIGHT=64, SLOTS=8,
       FRAME_BYTES=PITCH*MAX_HEIGHT*3/2, GUARD=256, MAX_PACKET=1024*1024 };
typedef struct {
    AVPacket *pkt;
    uint8_t *input, *surface;
    uint32_t token;
    bool used, ready;
} Slot;
typedef struct {
    OSMutex lock;
    void *work;
    Slot slots[SLOTS];
    unsigned queue[SLOTS], count;
    bool opened, begun, accepting, failed;
} Session;
typedef struct {
    const AVClass *class;
    int buffered;
    Session *session;
    uint32_t next_token;
    bool eof, failed, poisoned;
} WiiUContext;

static void clear_slot(Slot *slot)
{
    av_packet_free(&slot->pkt);
    free(slot->input);
    free(slot->surface);
    memset(slot,0,sizeof(*slot));
}

static void output_callback(H264DecodeOutput *out)
{
    // WUT user pointer belongs to separate session, never to AVCodecContext.
    if(!out || !out->userMemory) return;
    Session *s=out->userMemory;
    OSLockMutex(&s->lock);
    if(!s->accepting) goto done;
    if(out->frameCount<=0 || out->frameCount>SLOTS || !out->decodeResults) {
        s->failed=true;goto done;
    }
    for(int j=0;j<out->frameCount;++j) {
        const H264DecodeResult *f=out->decodeResults[j];
        unsigned i;
        for(i=0;i<SLOTS;++i)
            if(f && s->slots[i].used && !s->slots[i].ready &&
                f->timestamp==(double)s->slots[i].token &&
                f->framebuffer==s->slots[i].surface) break;
        if(!f || i==SLOTS || s->count==SLOTS || f->status!=100 ||
            f->width!=WIDTH || f->height!=HEIGHT || f->nextLine!=PITCH ||
            f->cropEnableFlag) {
            s->failed=true;break;
        }
        s->slots[i].ready=true;
        s->queue[s->count++]=i;
    }
done:
    OSUnlockMutex(&s->lock);
}

static bool api_ok(H264Error r) { return r==H264_ERROR_OK; }

// End può invocare callback: non detenere il mutex attraverso WUT.
// Close fallito conserva la sessione/memoria potenzialmente ancora posseduta
// dal decoder, con accepting=false; l'errore è terminale.
static int end_session(Session *s)
{
    if(!s || !s->begun) return 0;
    H264Error e=H264DECEnd(s->work);
    if(!api_ok(e)) return AVERROR_EXTERNAL;
    s->begun=false;
    return 0;
}
static int close_session(WiiUContext *c)
{
    Session *s=c->session;
    if(!s) return 0;
    c->session=NULL;
    int ret=end_session(s);
    OSLockMutex(&s->lock);
    s->accepting=false;
    OSUnlockMutex(&s->lock);
    if(s->opened && !api_ok(H264DECClose(s->work))) {
        c->failed=c->poisoned=true;
        return AVERROR_EXTERNAL;
    }
    for(unsigned i=0;i<SLOTS;++i) clear_slot(&s->slots[i]);
    free(s->work);
    av_free(s);
    return ret;
}

// Apertura differita sul primo SPS realmente presente. Questo gate limita
// intenzionalmente la capacità ai 96x48 Baseline progressivi già provati.
static int start_session(AVCodecContext *avctx,const AVPacket *pkt)
{
    WiiUContext *c=avctx->priv_data;
    size_t off=0,len=0,start=0,header=0;
    int32_t w=0,h=0;
    uint32_t req=0;
    if(pkt->size<=0 || pkt->size>MAX_PACKET ||
       !AnnexBFindSps(pkt->data,(size_t)pkt->size,&off,&len) ||
       !AnnexBNextNal(pkt->data+off,len,0,&start,&header) ||
       len-header<4 || pkt->data[off+header+1]!=66 ||
       pkt->data[off+header+3]!=10)
        return AVERROR_INVALIDDATA;
    if(!api_ok(H264DECGetImageSize(pkt->data+off,(int32_t)len,0,&w,&h)) ||
       w!=WIDTH || h!=HEIGHT ||
       (avctx->coded_width && avctx->coded_width!=w) ||
       (avctx->coded_height && avctx->coded_height!=h))
        return AVERROR_INVALIDDATA;
    if(!api_ok(H264DECMemoryRequirement(66,10,w,MAX_HEIGHT,&req)) ||
       !req || req>16*1024*1024)
        return AVERROR_EXTERNAL;
    Session *s=av_mallocz(sizeof(*s));
    if(!s) return AVERROR(ENOMEM);
    OSInitMutex(&s->lock);
    s->work=memalign(256,req);
    if(!s->work) {av_free(s);return AVERROR(ENOMEM);}
    memset(s->work,0,req);
    c->session=s;
    if(!api_ok(H264DECInitParam((int32_t)req,s->work)) ||
       !api_ok(H264DECOpen(s->work))) goto fail;
    s->opened=true;
    void *user=s;
    if(!api_ok(H264DECSetParam_FPTR_OUTPUT(s->work,output_callback)) ||
       !api_ok(H264DECSetParam_USER_MEMORY(s->work,&user)) ||
       !api_ok(H264DECSetParam_OUTPUT_PER_FRAME(s->work,c->buffered?0:1)) ||
       !api_ok(H264DECBegin(s->work))) goto fail;
    s->begun=true;
    s->accepting=true;
    avctx->width=avctx->coded_width=w;
    avctx->height=avctx->coded_height=h;
    avctx->pix_fmt=avctx->sw_pix_fmt=AV_PIX_FMT_NV12;
    return 0;
fail:
    close_session(c);
    return AVERROR_EXTERNAL;
}

static int submit_packet(WiiUContext *c,AVPacket *pkt)
{
    Session *s=c->session;
    if(pkt->size<=0 || pkt->size>MAX_PACKET || c->next_token==UINT32_MAX)
        return AVERROR_INVALIDDATA;
    unsigned i;
    OSLockMutex(&s->lock);
    for(i=0;i<SLOTS;++i) if(!s->slots[i].used) break;
    OSUnlockMutex(&s->lock);
    // receive_frame verifica sempre coda pronta prima di leggere packet.
    // 8 slot > 5 frame bufferizzati da HLE; overflow è errore esplicito.
    if(i==SLOTS) return AVERROR(ENOSPC);
    Slot *slot=&s->slots[i];
    slot->pkt=av_packet_alloc();
    const unsigned size=((unsigned)pkt->size+255)&~255U;
    slot->input=memalign(256,size);
    slot->surface=memalign(256,FRAME_BYTES+GUARD);
    if(!slot->pkt || !slot->input || !slot->surface) {
        clear_slot(slot);return AVERROR(ENOMEM);
    }
    memset(slot->input,0,size);
    memcpy(slot->input,pkt->data,pkt->size);
    memset(slot->surface,0xa5,FRAME_BYTES+GUARD);
    DCFlushRange(slot->input,size);
    DCFlushRange(slot->surface,FRAME_BYTES+GUARD);
    av_packet_move_ref(slot->pkt,pkt);
    OSLockMutex(&s->lock);
    slot->token=++c->next_token;
    slot->used=true;
    OSUnlockMutex(&s->lock);
    if(!api_ok(H264DECSetBitstream(s->work,slot->input,slot->pkt->size,
                                  (double)slot->token)))
        return AVERROR_EXTERNAL;
    H264Error e=H264DECExecute(s->work,slot->surface);
    if(!api_ok(e) && (unsigned)e!=0xe4) return AVERROR_EXTERNAL;
    return 0;
}

// 0: AVFrame restituito; EAGAIN: coda vuota; errori non mascherati.
static int pop_frame(AVCodecContext *avctx,AVFrame *frame)
{
    WiiUContext *c=avctx->priv_data;
    Session *s=c->session;
    if(!s) return AVERROR(EAGAIN);
    OSLockMutex(&s->lock);
    if(s->failed) {OSUnlockMutex(&s->lock);return AVERROR_EXTERNAL;}
    if(!s->count) {OSUnlockMutex(&s->lock);return AVERROR(EAGAIN);}
    unsigned i=s->queue[0];
    memmove(s->queue,s->queue+1,(--s->count)*sizeof(s->queue[0]));
    Slot *slot=&s->slots[i];
    OSUnlockMutex(&s->lock);
    DCInvalidateRange(slot->surface,FRAME_BYTES+GUARD);
    int ret=0;
    for(unsigned n=FRAME_BYTES;n<FRAME_BYTES+GUARD;++n)
        if(slot->surface[n]!=0xa5) {ret=AVERROR_INVALIDDATA;goto done;}
    frame->format=AV_PIX_FMT_NV12;
    frame->width=WIDTH;
    frame->height=HEIGHT;
    ret=ff_get_buffer(avctx,frame,0);
    if(ret<0) goto done;
    ret=ff_decode_frame_props_from_pkt(avctx,frame,slot->pkt);
    if(ret<0) goto done;
    frame->pkt_dts=slot->pkt->dts;
    if(frame->linesize[0]<WIDTH || frame->linesize[1]<WIDTH) {
        ret=AVERROR_INVALIDDATA;goto done;
    }
    // Buffer FFmpeg autonomo: valido dopo riuso della superficie, flush,
    // chiusura del decoder e trasferimento riferimento al renderer.
    const uint8_t *src[4]={slot->surface,slot->surface+PITCH*HEIGHT,NULL,NULL};
    const int stride[4]={PITCH,PITCH,0,0};
    av_image_copy(frame->data,frame->linesize,src,stride,AV_PIX_FMT_NV12,WIDTH,HEIGHT);
done:
    OSLockMutex(&s->lock);
    clear_slot(slot);
    OSUnlockMutex(&s->lock);
    if(ret<0) av_frame_unref(frame);
    return ret;
}

static int wiiu_receive_frame(AVCodecContext *avctx,AVFrame *frame)
{
    WiiUContext *c=avctx->priv_data;
    if(c->failed) return AVERROR_EXTERNAL;
    for(unsigned n=0;n<SLOTS+2;++n) {
        int ret=pop_frame(avctx,frame);
        if(ret!=AVERROR(EAGAIN)) {
            if(ret<0)c->failed=true;
            return ret;
        }
        if(c->eof) {
            if(c->session) {
                for(unsigned i=0;i<SLOTS;++i)
                    if(c->session->slots[i].used) {
                        c->failed=true;return AVERROR_INVALIDDATA;
                    }
            }
            return AVERROR_EOF;
        }
        AVPacket *pkt=av_packet_alloc();
        if(!pkt) return AVERROR(ENOMEM);
        ret=ff_decode_get_packet(avctx,pkt);
        if(ret==AVERROR_EOF) {
            av_packet_free(&pkt);
            c->eof=true;
            ret=end_session(c->session);
            if(ret<0) {c->failed=true;return ret;}
            continue;
        }
        if(ret<0) {av_packet_free(&pkt);return ret;}
        if(!c->session) ret=start_session(avctx,pkt);
        if(ret>=0) ret=submit_packet(c,pkt);
        av_packet_free(&pkt);
        if(ret<0) {c->failed=true;return ret;}
    }
    c->failed=true;
    return AVERROR_INVALIDDATA;
}
static av_cold int wiiu_init(AVCodecContext *avctx)
{
    avctx->pix_fmt=avctx->sw_pix_fmt=AV_PIX_FMT_NV12;
    return 0;
}
static av_cold int wiiu_close(AVCodecContext *avctx)
{
    return close_session(avctx->priv_data);
}
static void wiiu_flush(AVCodecContext *avctx)
{
    WiiUContext *c=avctx->priv_data;
    // End e Close vecchia generazione; callback pendenti non vengono
    // emessi a Kodi dopo seek, ma i frame già referenziati restano validi.
    int ret=close_session(c);
    c->eof=false;
    c->failed=c->poisoned || ret<0;
    // next_token deliberatamente non riportato a zero.
}
#define OFFSET(x) offsetof(WiiUContext,x)
static const AVOption options[]={
    {"wiiu_buffered","Wii U output differito (gate)",OFFSET(buffered),
      AV_OPT_TYPE_BOOL,{.i64=0},0,1,AV_OPT_FLAG_VIDEO_PARAM|AV_OPT_FLAG_DECODING_PARAM},
    {NULL}
};
static const AVClass wiiu_class={
    .class_name="h264_wiiu decoder",
    .item_name=av_default_item_name,
    .option=options,
    .version=LIBAVUTIL_VERSION_INT,
};
static const enum AVPixelFormat formats[]={AV_PIX_FMT_NV12,AV_PIX_FMT_NONE};
const FFCodec ff_h264_wiiu_decoder={
    .p.name="h264_wiiu",
    CODEC_LONG_NAME("Wii U H264 OS API gate"),
    .p.type=AVMEDIA_TYPE_VIDEO,
    .p.id=AV_CODEC_ID_H264,
    .p.capabilities=AV_CODEC_CAP_HARDWARE|AV_CODEC_CAP_DELAY|AV_CODEC_CAP_DR1|AV_CODEC_CAP_AVOID_PROBING,
    .p.priv_class=&wiiu_class,
    .p.pix_fmts=formats,
    .p.wrapper_name="wiiu",
    .priv_data_size=sizeof(WiiUContext),
    .init=wiiu_init,
    .close=wiiu_close,
    .flush=wiiu_flush,
    FF_CODEC_RECEIVE_FRAME_CB(wiiu_receive_frame),
    .bsfs="h264_mp4toannexb",
    .caps_internal=FF_CODEC_CAP_NOT_INIT_THREADSAFE|FF_CODEC_CAP_INIT_CLEANUP|
                   FF_CODEC_CAP_SETS_FRAME_PROPS|FF_CODEC_CAP_SETS_PKT_DTS,
};
