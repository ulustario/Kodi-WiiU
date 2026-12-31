/* FFmpeg6: AVCC packet boundary, BSF e decoder reali. Dati sintetici originali. */
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <libavcodec/avcodec.h>
#include <libavcodec/bsf.h>
#include <libavutil/opt.h>
#include <libavutil/mem.h>
#include <libavutil/buffer.h>
#include <libavutil/error.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "avcc_fixture.h"

_Static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
static int64_t pts_for(unsigned index,unsigned base)
{
    return (int64_t)base+index*3607;
}
static uint32_t token_for(unsigned index,unsigned base)
{
    return UINT32_C(0xacce0000)+base+index;
}
static AVPacket *make_packet(unsigned index,unsigned base)
{
    uint8_t bytes[AVCC_PACKET_CAP];
    size_t n=make_avcc_au(index,bytes,sizeof(bytes));
    AVPacket *p=av_packet_alloc();
    if(!n || !p || av_new_packet(p,(int)n)<0){av_packet_free(&p);return NULL;}
    memcpy(p->data,bytes,n);
    p->pts=p->dts=pts_for(index,base);
    p->duration=3600;
    p->flags=AV_PKT_FLAG_KEY;
    p->opaque_ref=av_buffer_alloc(sizeof(uint32_t));
    if(!p->opaque_ref){av_packet_free(&p);return NULL;}
    uint32_t token=token_for(index,base);
    memcpy(p->opaque_ref->data,&token,sizeof(token));
    return p;
}
static uint8_t *new_config(int *size)
{
    uint8_t config[AVCC_CONFIG_CAP];
    size_t n=make_avcc_config(config,sizeof(config));
    if(!n)return NULL;
    uint8_t *p=av_mallocz(n+AV_INPUT_BUFFER_PADDING_SIZE);
    if(!p)return NULL;
    memcpy(p,config,n);*size=(int)n;return p;
}
static bool verify_meta(const AVPacket *p,unsigned index,unsigned base)
{
    uint32_t token=0;
    if(!p || p->pts!=pts_for(index,base) || p->dts!=pts_for(index,base) ||
       p->duration!=3600 || !(p->flags&AV_PKT_FLAG_KEY) ||
       !p->opaque_ref || p->opaque_ref->size!=sizeof(token))return false;
    memcpy(&token,p->opaque_ref->data,sizeof(token));
    return token==token_for(index,base);
}
static bool verify_bsf_packet(const AVPacket *p,unsigned index,unsigned base)
{
    Nal want[4],got[4];
    if(!verify_meta(p,index,base) || p->size<=0 ||
       !source_au(index,want) || !split_nals(p->data,(size_t)p->size,got,4))
        return false;
    for(unsigned i=0;i<4;++i)
        if(!same_nal(want[i],got[i]))return false;
    return true;
}
static int prove_bsf(void)
{
    AVBSFContext *bsf=NULL;
    AVPacket *out=av_packet_alloc();
    const AVBitStreamFilter *filter=av_bsf_get_by_name("h264_mp4toannexb");
    int ret=AVERROR(ENOMEM);
    if(!out || !filter)goto done;
    ret=av_bsf_alloc(filter,&bsf);
    if(ret<0)goto done;
    bsf->par_in->codec_type=AVMEDIA_TYPE_VIDEO;
    bsf->par_in->codec_id=AV_CODEC_ID_H264;
    bsf->par_in->extradata=new_config(&bsf->par_in->extradata_size);
    bsf->time_base_in=(AVRational){1,90000};
    if(!bsf->par_in->extradata){ret=AVERROR(ENOMEM);goto done;}
    ret=av_bsf_init(bsf);
    if(ret<0)goto done;
    Nal got[2],want[4];
    if(bsf->par_out->extradata_size<=0 ||
       !split_nals(bsf->par_out->extradata,(size_t)bsf->par_out->extradata_size,got,2) ||
       !source_au(0,want) || !same_nal(got[0],want[1]) || !same_nal(got[1],want[2])) {
        ret=AVERROR_INVALIDDATA;goto done;
    }
    OSReport("KODI_WIIU_AVCC_CONFIG avcc=%d annexb=%d sps_pps=1\n",
        bsf->par_in->extradata_size,bsf->par_out->extradata_size);
    for(unsigned i=0;i<FIXTURE_FRAMES;++i) {
        AVPacket *in=make_packet(i,0);
        if(!in){ret=AVERROR(ENOMEM);goto done;}
        ret=av_bsf_send_packet(bsf,in);
        av_packet_free(&in);
        if(ret<0)goto done;
        ret=av_bsf_receive_packet(bsf,out);
        if(ret<0)goto done;
        if(!verify_bsf_packet(out,i,0)){ret=AVERROR_INVALIDDATA;goto done;}
        OSReport("KODI_WIIU_AVCC_BSF index=%u nal_payloads=4 metadata=1 pts=%lld\n",
            i,(long long)out->pts);
        av_packet_unref(out);
        if(av_bsf_receive_packet(bsf,out)!=AVERROR(EAGAIN)){
            ret=AVERROR_INVALIDDATA;goto done;
        }
    }
    ret=av_bsf_send_packet(bsf,NULL);
    if(ret<0 || av_bsf_receive_packet(bsf,out)!=AVERROR_EOF){
        ret=AVERROR_INVALIDDATA;goto done;
    }
    av_bsf_flush(bsf);
    AVPacket *again=make_packet(0,90000);
    if(!again){ret=AVERROR(ENOMEM);goto done;}
    ret=av_bsf_send_packet(bsf,again);
    av_packet_free(&again);
    if(ret<0 || av_bsf_receive_packet(bsf,out)<0 ||
       !verify_bsf_packet(out,0,90000)){ret=AVERROR_INVALIDDATA;goto done;}
    OSReport("KODI_WIIU_AVCC_BSF_RESET eof=1 sps_pps=1 metadata=1\n");
    ret=0;
done:
    av_packet_free(&out);
    av_bsf_free(&bsf);
    return ret;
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
static bool verify_frame(const AVFrame *f,unsigned index,unsigned base,
                         bool hw,uint32_t *actual)
{
    uint32_t token=0;
    if(!f || index>=FIXTURE_FRAMES || !f->buf[0] || !f->data[0] || !f->data[1] ||
       f->format!=(hw?AV_PIX_FMT_NV12:AV_PIX_FMT_YUV420P) ||
       f->width!=FIXTURE_WIDTH || f->height!=FIXTURE_HEIGHT ||
       f->linesize[0]<FIXTURE_WIDTH || f->pts!=pts_for(index,base) ||
       f->duration!=3600 || !f->opaque_ref || f->opaque_ref->size!=sizeof(token))
        return false;
    // DTS verificato sul wrapper HLE e nel BSF; il decoder software
    // può riordinarlo in funzione del ritardo di decode.
    if(hw && f->pkt_dts!=pts_for(index,base))return false;
    memcpy(&token,f->opaque_ref->data,sizeof(token));
    if(token!=token_for(index,base))return false;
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
    unsigned base,sent,got;
    AVFrame *frame,*held;
} DecodeGate;
static int receive(DecodeGate *g,AVCodecContext *ctx)
{
    for(unsigned i=0;i<=FIXTURE_FRAMES;++i) {
        int ret=avcodec_receive_frame(ctx,g->frame);
        if(ret<0)return ret;
        uint32_t crc[3];
        if(!verify_frame(g->frame,g->got,g->base,g->hw,crc)) {
            OSReport("KODI_WIIU_AVCC_BAD_FRAME hw=%u index=%u pts=%lld dts=%lld fmt=%d duration=%lld ref=%u\n",
                (unsigned)g->hw,g->got,(long long)g->frame->pts,
                (long long)g->frame->pkt_dts,g->frame->format,
                (long long)g->frame->duration,(unsigned)(g->frame->opaque_ref!=NULL));
            return AVERROR_INVALIDDATA;
        }
        if(!g->got) {
            g->held=av_frame_clone(g->frame);
            if(!g->held)return AVERROR(ENOMEM);
        }
        OSReport("KODI_WIIU_AVCC_FRAME hw=%u index=%u pts=%lld crc=%08x/%08x/%08x metadata=1\n",
            (unsigned)g->hw,g->got,(long long)g->frame->pts,
            (unsigned)crc[0],(unsigned)crc[1],(unsigned)crc[2]);
        ++g->got;
        av_frame_unref(g->frame);
        if(!verify_frame(g->held,0,g->base,g->hw,NULL))return AVERROR_INVALIDDATA;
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
static int decode(bool hw)
{
    const AVCodec *codec=avcodec_find_decoder_by_name(hw?"h264_wiiu":"h264");
    AVCodecContext *ctx=codec?avcodec_alloc_context3(codec):NULL;
    DecodeGate g={.hw=hw,.base=hw?90000:180000,.frame=av_frame_alloc()};
    int ret=AVERROR(ENOMEM);
    if(!ctx || !g.frame)goto done;
    ctx->extradata=new_config(&ctx->extradata_size);
    if(!ctx->extradata)goto done;
    ctx->pkt_timebase=(AVRational){1,90000};
    ctx->thread_count=1;
    ctx->flags|=AV_CODEC_FLAG_COPY_OPAQUE;
    if(hw) {
        ret=av_opt_set_int(ctx->priv_data,"wiiu_buffered",1,0);
        if(ret<0)goto done;
    }
    ret=avcodec_open2(ctx,codec,NULL);
    if(ret<0)goto done;
    for(unsigned i=0;i<FIXTURE_FRAMES;++i) {
        AVPacket *p=make_packet(i,g.base);
        if(!p){ret=AVERROR(ENOMEM);goto done;}
        ret=send(&g,ctx,p);
        av_packet_free(&p);
        if(ret<0)goto done;
        ++g.sent;
        ret=receive(&g,ctx);
        if(ret!=AVERROR(EAGAIN))goto done;
    }
    unsigned before=g.got;
    ret=send(&g,ctx,NULL);
    if(ret<0)goto done;
    ret=receive(&g,ctx);
    if(ret!=AVERROR_EOF || g.sent!=FIXTURE_FRAMES || g.got!=FIXTURE_FRAMES ||
       (hw && before!=3)) {ret=AVERROR_INVALIDDATA;goto done;}
    OSReport("KODI_WIIU_AVCC_DRAIN hw=%u sent=%u before=%u after=%u\n",
        (unsigned)hw,g.sent,before,g.got);
    avcodec_flush_buffers(ctx);
    if(!verify_frame(g.held,0,g.base,hw,NULL)){ret=AVERROR_INVALIDDATA;goto done;}
    avcodec_free_context(&ctx);
    if(!verify_frame(g.held,0,g.base,hw,NULL)){ret=AVERROR_INVALIDDATA;goto done;}
    OSReport("KODI_WIIU_AVCC_HELD hw=%u after_flush=1 after_close=1\n",(unsigned)hw);
    ret=0;
done:
    av_frame_free(&g.frame);
    av_frame_free(&g.held);
    avcodec_free_context(&ctx);
    if(ret<0) OSReport("KODI_WIIU_AVCC_DECODE_ERROR hw=%u rc=%d sent=%u got=%u\n",
        (unsigned)hw,ret,g.sent,g.got);
    return ret;
}
int main(void)
{
    WHBProcInit();
    int ret=prove_bsf();
    if(ret<0) OSReport("KODI_WIIU_AVCC_BSF_ERROR rc=%d\n",ret);
    if(!ret)ret=decode(true);
    if(!ret)ret=decode(false);
    OSReport("KODI_WIIU_AVCC_%s rc=%d (packet boundary, not MP4 demux or ASIC)\n",
        !ret?"PASS":"FAIL",!ret?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ret?1:0;
}
