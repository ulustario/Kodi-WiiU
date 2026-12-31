/* Gate dipendenze reali libavfilter/libswscale; immagini procedurali originali. */
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <stdbool.h>
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <libavutil/avutil.h>
#include <libavutil/error.h>
#include <libavutil/frame.h>
#include <libavutil/mathematics.h>
#include <libavutil/mem.h>
#include <libavutil/opt.h>
#include <libavfilter/avfilter.h>
#include <libavfilter/buffersink.h>
#include <libavfilter/buffersrc.h>
#include <libswscale/swscale.h>

_Static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
enum { W=32,H=24 };
typedef struct {
    AVFilterGraph* graph;
    AVFilterContext *src,*sink;
} Graph;

static void graph_close(Graph *g)
{
    avfilter_graph_free(&g->graph);
    g->src=NULL;g->sink=NULL;
}
static int graph_open(Graph *g,const char *filters,enum AVPixelFormat output_fmt)
{
    int ret=AVERROR(ENOMEM);
    g->graph=avfilter_graph_alloc();
    if(!g->graph)return ret;
    g->graph->nb_threads=1;
    const AVFilter *src=avfilter_get_by_name("buffer"),*sink=avfilter_get_by_name("buffersink");
    if(!src||!sink)return AVERROR_FILTER_NOT_FOUND;
    char args[128];
    int written=snprintf(args,sizeof(args),"video_size=%dx%d:pix_fmt=%d:time_base=1/25:pixel_aspect=1/1",W,H,AV_PIX_FMT_YUV420P);
    if(written<0||(size_t)written>=sizeof(args))return AVERROR(EINVAL);
    ret=avfilter_graph_create_filter(&g->src,src,"src",args,NULL,g->graph);
    if(ret<0)return ret;
    ret=avfilter_graph_create_filter(&g->sink,sink,"sink",NULL,NULL,g->graph);
    if(ret<0)return ret;
    const enum AVPixelFormat pix_fmts[]={output_fmt,AV_PIX_FMT_NONE};
    ret=av_opt_set_int_list(g->sink,"pix_fmts",pix_fmts,AV_PIX_FMT_NONE,AV_OPT_SEARCH_CHILDREN);
    if(ret<0)return ret;
    if(filters&&filters[0]) {
        AVFilterInOut *outputs=avfilter_inout_alloc(),*inputs=avfilter_inout_alloc();
        if(!outputs||!inputs){ret=AVERROR(ENOMEM);goto parsed;}
        outputs->name=av_strdup("in");outputs->filter_ctx=g->src;outputs->pad_idx=0;
        inputs->name=av_strdup("out");inputs->filter_ctx=g->sink;inputs->pad_idx=0;
        if(!outputs->name||!inputs->name){ret=AVERROR(ENOMEM);goto parsed;}
        ret=avfilter_graph_parse_ptr(g->graph,filters,&inputs,&outputs,NULL);
parsed:
        avfilter_inout_free(&inputs);avfilter_inout_free(&outputs);
        if(ret<0)return ret;
    } else {
        ret=avfilter_link(g->src,0,g->sink,0);
        if(ret<0)return ret;
    }
    return avfilter_graph_config(g->graph,NULL);
}
static uint8_t sample(unsigned plane,int x,int y,bool constant)
{
    return (uint8_t)(constant?(37+plane*71):(17+plane*53+x*3+y*7));
}
static uint8_t pixel(const AVFrame *f,unsigned plane,int x,int y)
{
    return f->data[plane][(ptrdiff_t)y*f->linesize[plane]+x];
}
static AVFrame* make_frame(int64_t pts,bool constant,bool interlaced)
{
    AVFrame *f=av_frame_alloc();
    if(!f)return NULL;
    f->format=AV_PIX_FMT_YUV420P;f->width=W;f->height=H;
    f->pts=pts;f->sample_aspect_ratio=(AVRational){1,1};
    f->interlaced_frame=interlaced;f->top_field_first=interlaced;
    if(av_frame_get_buffer(f,32)<0){av_frame_free(&f);return NULL;}
    for(unsigned p=0;p<3;++p) {
        const int pw=W>>(p!=0),ph=H>>(p!=0);
        for(int y=0;y<ph;++y)for(int x=0;x<pw;++x)
            f->data[p][(ptrdiff_t)y*f->linesize[p]+x]=sample(p,x,y,constant);
    }
    return f;
}
static bool validate_planar(const AVFrame *f,int w,int h,bool constant,unsigned transform)
{
    if(!f||f->format!=AV_PIX_FMT_YUV420P||f->width!=w||f->height!=h)return false;
    for(unsigned p=0;p<3;++p) {
        if(!f->data[p])return false;
        int pw=w>>(p!=0),ph=h>>(p!=0),sw=W>>(p!=0),sh=H>>(p!=0);
        for(int y=0;y<ph;++y)for(int x=0;x<pw;++x) {
            int sx=x,sy=y;
            if(transform==1){sx=sw-1-x;sy=sh-1-y;}
            if(transform==2){sx=y;sy=sh-1-x;}
            if(pixel(f,p,x,y)!=sample(p,sx,sy,constant))return false;
        }
    }
    return true;
}
static bool validate_nv12(const AVFrame *f)
{
    if(!f||f->format!=AV_PIX_FMT_NV12||f->width!=W||f->height!=H||!f->data[0]||!f->data[1])
        return false;
    for(int y=0;y<H;++y)for(int x=0;x<W;++x)
        if(pixel(f,0,x,y)!=sample(0,x,y,false))return false;
    for(int y=0;y<H/2;++y)for(int x=0;x<W/2;++x)
        if(pixel(f,1,x*2,y)!=sample(1,x,y,false)||pixel(f,1,x*2+1,y)!=sample(2,x,y,false))return false;
    return true;
}
static bool check_pts(const Graph *g,const AVFrame *f,int64_t wanted)
{
    AVRational tb=av_buffersink_get_time_base(g->sink);
    return tb.num>0&&tb.den>0&&f->pts!=AV_NOPTS_VALUE&&
        av_compare_ts(f->pts,tb,wanted,(AVRational){1,25})==0;
}
static bool one_graph(const char *filters,enum AVPixelFormat fmt,
                      int w,int h,bool constant,unsigned transform)
{
    Graph g={0};
    AVFrame *input=make_frame(7,constant,false),*out=av_frame_alloc();
    bool ok=false;
    int ret=AVERROR(ENOMEM);
    if(!input||!out)goto done;
    ret=graph_open(&g,filters,fmt);
    if(ret<0)goto done;
    ret=av_buffersrc_add_frame_flags(g.src,input,AV_BUFFERSRC_FLAG_KEEP_REF);
    if(ret<0)goto done;
    ret=av_buffersink_get_frame(g.sink,out);
    if(ret<0)goto done;
    if(!check_pts(&g,out,7)||!validate_planar(input,W,H,constant,0))goto done;
    if(fmt==AV_PIX_FMT_NV12) {
        if(!validate_nv12(out))goto done;
    } else if(!validate_planar(out,w,h,constant,transform))goto done;
    av_frame_unref(out);
    ret=av_buffersrc_add_frame_flags(g.src,NULL,0);
    if(ret<0)goto done;
    ret=av_buffersink_get_frame(g.sink,out);
    if(ret!=AVERROR_EOF)goto done;
    ok=true;
done:
    av_frame_free(&out);av_frame_free(&input);
    graph_close(&g);
    if(!ok)OSReport("KODI_FILTER_TRACE graph_failed filter=%s rc=%d\n",filters,ret);
    return ok&&!g.graph&&!g.src&&!g.sink;
}
static bool direct_swscale(void)
{
    AVFrame *src=make_frame(0,false,false),*dst=av_frame_alloc();
    struct SwsContext* sw=NULL;
    bool ok=false;
    if(!src||!dst)goto done;
    dst->format=AV_PIX_FMT_NV12;dst->width=W;dst->height=H;
    if(av_frame_get_buffer(dst,32)<0)goto done;
    sw=sws_getContext(W,H,AV_PIX_FMT_YUV420P,W,H,AV_PIX_FMT_NV12,SWS_POINT,NULL,NULL,NULL);
    if(!sw)goto done;
    if(sws_scale(sw,(const uint8_t* const*)src->data,src->linesize,0,H,dst->data,dst->linesize)!=H||
        !validate_nv12(dst)||!validate_planar(src,W,H,false,0))goto done;
    ok=true;
done:
    sws_freeContext(sw);av_frame_free(&src);av_frame_free(&dst);
    return ok;
}
static int drain_bwdif(Graph *g,AVFrame *out,unsigned *seen)
{
    for(unsigned attempts=0;attempts<8;++attempts) {
        int ret=av_buffersink_get_frame(g->sink,out);
        if(ret<0)return ret;
        if(*seen>=3||!check_pts(g,out,*seen)||out->interlaced_frame||
            !validate_planar(out,W,H,true,0))return AVERROR_INVALIDDATA;
        ++*seen;
        av_frame_unref(out);
    }
    return AVERROR_INVALIDDATA;
}
static bool bwdif_graph(void)
{
    Graph g={0};
    AVFrame *out=av_frame_alloc();
    unsigned seen=0;
    bool ok=false;
    int ret=AVERROR(ENOMEM);
    if(!out)goto done;
    ret=graph_open(&g,"bwdif=0:-1:1",AV_PIX_FMT_YUV420P);
    if(ret<0)goto done;
    for(unsigned i=0;i<3;++i) {
        AVFrame *in=make_frame(i,true,true);
        if(!in){ret=AVERROR(ENOMEM);goto done;}
        ret=av_buffersrc_add_frame_flags(g.src,in,AV_BUFFERSRC_FLAG_KEEP_REF);
        av_frame_free(&in);
        if(ret<0)goto done;
        ret=drain_bwdif(&g,out,&seen);
        if(ret!=AVERROR(EAGAIN))goto done;
    }
    ret=av_buffersrc_add_frame_flags(g.src,NULL,0);
    if(ret<0)goto done;
    ret=drain_bwdif(&g,out,&seen);
    ok=ret==AVERROR_EOF&&seen==3;
done:
    av_frame_free(&out);
    graph_close(&g);
    if(!ok)OSReport("KODI_FILTER_TRACE bwdif_failed rc=%d count=%u\n",ret,seen);
    return ok&&!g.graph&&!g.src&&!g.sink;
}
static bool negative_graph(void)
{
    Graph g={0};
    int ret=graph_open(&g,"kodi_no_such_filter",AV_PIX_FMT_YUV420P);
    graph_close(&g);
    // Verifica anche una liberazione ripetuta del puntatore nullo.
    graph_close(&g);
    return ret<0&&!g.graph&&!g.src&&!g.sink;
}
int main(void)
{
    WHBProcInit();
    bool ok=one_graph("vflip,hflip",AV_PIX_FMT_YUV420P,W,H,false,1);
    if(ok)OSReport("KODI_WIIU_FILTER_FLIP pixels=1 pts=7 input_retained=1 eof=1 freed=1\n");
    if(ok)ok=one_graph("transpose=1",AV_PIX_FMT_YUV420P,H,W,false,2);
    if(ok)OSReport("KODI_WIIU_FILTER_TRANSPOSE width=24 height=32 pixels=1 pts=7 eof=1 freed=1\n");
    if(ok)ok=one_graph("format=pix_fmts=nv12",AV_PIX_FMT_NV12,W,H,false,0);
    if(ok)OSReport("KODI_WIIU_FILTER_NV12 graph=1 y=1 uv=1 pts=7 eof=1 freed=1\n");
    if(ok)ok=direct_swscale();
    if(ok)OSReport("KODI_WIIU_FILTER_SWSCALE y=1 uv=1 input_retained=1 freed=1\n");
    if(ok)ok=one_graph("scale=16:12:flags=neighbor",AV_PIX_FMT_YUV420P,16,12,true,0);
    if(ok)OSReport("KODI_WIIU_FILTER_SCALE width=16 height=12 constant_planes=1 pts=7 eof=1 freed=1\n");
    if(ok)ok=bwdif_graph();
    if(ok)OSReport("KODI_WIIU_FILTER_BWDIF sent=3 got=3 pts=1 constant_planes=1 progressive=1 eof=1 freed=1\n");
    if(ok)ok=negative_graph();
    if(ok)OSReport("KODI_WIIU_FILTER_NEGATIVE unknown_rejected=1 double_free_safe=1\n");
    OSReport("KODI_WIIU_FILTER_%s rc=%d (real FFmpeg dependencies, not Kodi FilterOpen)\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
