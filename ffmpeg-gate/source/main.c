#include <coreinit/debug.h>
#include <whb/proc.h>
#include <libavcodec/avcodec.h>
#include <libavcodec/version.h>
#include <libavutil/avutil.h>
#include <libavutil/version.h>
#include <libavutil/error.h>
#include <libavutil/pixfmt.h>
#include <libavutil/mathematics.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <errno.h>
#include "fixture_h264.h"

_Static_assert(sizeof(void*) == 4, "Wii U richiede ABI PPC32");
_Static_assert(LIBAVCODEC_VERSION_INT == AV_VERSION_INT(60,3,100), "FFmpeg 6.0.1 obbligatorio");
_Static_assert(LIBAVUTIL_VERSION_INT == AV_VERSION_INT(58,2,100), "libavutil 58.2.100 obbligatoria");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U richiede PowerPC big endian"
#endif

enum { PACKET_TICKS=3600, MAX_CHUNK=257, MAX_RETRY=32 };

typedef struct {
    AVCodecContext *codec;
    AVCodecParserContext *parser;
    AVPacket *packet;
    AVFrame *frame;
    unsigned cycle, sent, got;
} DecodeState;

static uint32_t crc_plane(const uint8_t *p, int stride, int width, int height)
{
    uint32_t crc=UINT32_C(0xffffffff);
    for (int y=0;y<height;++y) {
        for (int x=0;x<width;++x) {
            crc ^= p[x];
            for (unsigned bit=0;bit<8;++bit)
                crc=(crc>>1) ^ ((crc&1) ? UINT32_C(0xedb88320) : 0);
        }
        p += stride;
    }
    return crc ^ UINT32_C(0xffffffff);
}

// Verifica confrontando esclusivamente i pixel visibili, non padding o stride.
static int check_frame(DecodeState *s)
{
    const AVFrame *f=s->frame;
    if (s->got>=FIXTURE_FRAMES || f->width!=FIXTURE_WIDTH || f->height!=FIXTURE_HEIGHT ||
        f->format!=AV_PIX_FMT_YUV420P ||
        f->pts!=(int64_t)s->got*PACKET_TICKS) {
        OSReport("KODI_WIIU_FF6_BAD_FRAME cycle=%u index=%u width=%d height=%d fmt=%d pts=%lld\n",
                 s->cycle,s->got,f->width,f->height,f->format,(long long)f->pts);
        return AVERROR_INVALIDDATA;
    }
    uint32_t crc[3];
    for (int p=0;p<3;++p) {
        const int w=p ? FIXTURE_WIDTH/2 : FIXTURE_WIDTH;
        const int h=p ? FIXTURE_HEIGHT/2 : FIXTURE_HEIGHT;
        if (!f->data[p] || f->linesize[p]<w) return AVERROR_INVALIDDATA;
        crc[p]=crc_plane(f->data[p],f->linesize[p],w,h);
    }
    OSReport("KODI_WIIU_FF6_FRAME cycle=%u index=%u pts=%lld crc=%08x/%08x/%08x\n",
             s->cycle,s->got,(long long)f->pts,
             (unsigned)crc[0],(unsigned)crc[1],(unsigned)crc[2]);
    for (unsigned p=0;p<3;++p)
        if (crc[p]!=fixture_crc[s->got][p]) return AVERROR_INVALIDDATA;
    ++s->got;
    return 0;
}

// Ritorna EAGAIN/EOF quando non vi sono altri frame; propagare errori reali.
static int drain(DecodeState *s)
{
    for (;;) {
        int r=avcodec_receive_frame(s->codec,s->frame);
        if (r<0) return r;
        r=check_frame(s);
        av_frame_unref(s->frame);
        if (r<0) return r;
    }
}

static int send(DecodeState *s, const AVPacket *pkt)
{
    for (unsigned i=0;i<MAX_RETRY;++i) {
        const int r=avcodec_send_packet(s->codec,pkt);
        if (r==0) return 0;
        if (r!=AVERROR(EAGAIN)) return r;
        unsigned before=s->got;
        const int received=drain(s);
        if (received!=AVERROR(EAGAIN)) return received;
        if (s->got==before) return AVERROR_INVALIDDATA;
    }
    return AVERROR_INVALIDDATA;
}

static int submit_access_unit(DecodeState *s, uint8_t *data, int size)
{
    if (!data || size<=0 || s->sent>=FIXTURE_FRAMES) return AVERROR_INVALIDDATA;
    av_packet_unref(s->packet);
    // Parser può puntare a buffer interno o chunk corrente: libavcodec copia
    // il packet non reference-counted prima del ritorno di send_packet.
    s->packet->data=data;
    s->packet->size=size;
    s->packet->pts=s->packet->dts=(int64_t)s->sent*PACKET_TICKS;
    s->packet->duration=PACKET_TICKS;
    int r=send(s,s->packet);
    av_packet_unref(s->packet);
    if (r<0) return r;
    ++s->sent;
    r=drain(s);
    return r==AVERROR(EAGAIN) ? 0 : r;
}

static int decode_cycle(unsigned cycle)
{
    static const unsigned chunk_pattern[]={1,7,31,113,MAX_CHUNK};
    DecodeState s={0};
    s.cycle=cycle;
    int result=AVERROR(ENOMEM);
    const AVCodec *decoder=avcodec_find_decoder_by_name("h264");
    if (!decoder || decoder->id!=AV_CODEC_ID_H264) return AVERROR_DECODER_NOT_FOUND;
    s.codec=avcodec_alloc_context3(decoder);
    s.parser=av_parser_init(AV_CODEC_ID_H264);
    s.packet=av_packet_alloc();
    s.frame=av_frame_alloc();
    if (!s.codec || !s.parser || !s.packet || !s.frame) goto cleanup;
    s.codec->thread_count=1;
    s.codec->pkt_timebase=(AVRational){1,90000};
    s.codec->err_recognition=AV_EF_EXPLODE;
    result=avcodec_open2(s.codec,decoder,NULL);
    if (result<0) goto cleanup;

    size_t off=0, chunk_index=0;
    while (off<sizeof(fixture_h264)) {
        uint8_t input[MAX_CHUNK+AV_INPUT_BUFFER_PADDING_SIZE]={0};
        size_t len=chunk_pattern[chunk_index++%(sizeof(chunk_pattern)/sizeof(chunk_pattern[0]))];
        if (len>sizeof(fixture_h264)-off) len=sizeof(fixture_h264)-off;
        memcpy(input,fixture_h264+off,len);
        size_t used=0;
        unsigned steps=0;
        while (used<len) {
            uint8_t *out=NULL;
            int out_size=0;
            const int n=av_parser_parse2(s.parser,s.codec,&out,&out_size,
                                         input+used,(int)(len-used),
                                         AV_NOPTS_VALUE,AV_NOPTS_VALUE,(int64_t)(off+used));
            if (n<0 || (size_t)n>len-used || ++steps>2*MAX_CHUNK ||
                (!n && !out_size)) {
                result=AVERROR_INVALIDDATA;
                goto cleanup;
            }
            if (out_size>0) {
                result=submit_access_unit(&s,out,out_size);
                if (result<0) goto cleanup;
            }
            used+=(size_t)n;
        }
        off+=len;
    }
    // Ultima unità trattenuta dal parser, poi EOS decoder separato.
    for (unsigned i=0;i<MAX_RETRY;++i) {
        uint8_t *out=NULL;
        int out_size=0;
        const int n=av_parser_parse2(s.parser,s.codec,&out,&out_size,NULL,0,
                                    AV_NOPTS_VALUE,AV_NOPTS_VALUE,(int64_t)off);
        if (n!=0) { result=AVERROR_INVALIDDATA; goto cleanup; }
        if (!out_size) break;
        result=submit_access_unit(&s,out,out_size);
        if (result<0) goto cleanup;
        if (i==MAX_RETRY-1) { result=AVERROR_INVALIDDATA; goto cleanup; }
    }
    result=send(&s,NULL);
    if (result<0) goto cleanup;
    result=drain(&s);
    if (result!=AVERROR_EOF || s.sent!=FIXTURE_FRAMES || s.got!=FIXTURE_FRAMES) {
        result=AVERROR_INVALIDDATA;
        goto cleanup;
    }
    result=0;
cleanup:
    OSReport("KODI_WIIU_FF6_DRAIN cycle=%u packets=%u frames=%u result=%d\n",
             cycle,s.sent,s.got,result);
    av_frame_free(&s.frame);
    av_packet_free(&s.packet);
    if (s.parser) av_parser_close(s.parser);
    avcodec_free_context(&s.codec);
    return result;
}

int main(void)
{
    WHBProcInit();
    int result=-1;
    OSReport("KODI_WIIU_FF6_ABI ppc32 big_endian avcodec=%u avutil=%u\n",
             avcodec_version(),avutil_version());
    if (avcodec_version()==LIBAVCODEC_VERSION_INT && avutil_version()==LIBAVUTIL_VERSION_INT) {
        result=decode_cycle(0);
        if (result==0) result=decode_cycle(1);
    }
    OSReport("KODI_WIIU_FF6_PPC_%s rc=%d (software guest decode only)\n",
             result==0 ? "PASS" : "FAIL",result==0 ? 0 : 1);
    WHBProcStopRunning();
    (void)WHBProcIsRunning();
    WHBProcShutdown();
    return result==0 ? 0 : 1;
}
