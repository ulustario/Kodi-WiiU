/* Original Dispose and FilterClose: ownership reale FFmpeg, software-only. */
#include "kodi_dispose_original.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
extern "C" {
#include <libavfilter/buffersrc.h>
#include <libavutil/buffer.h>
#include <libavutil/mem.h>
#include <libavutil/avutil.h>
}
#include <cstdio>
#include <cstring>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
#define SAY(s) OSReport("%s\n",s)
#define SAY_STATUS(...) OSReport(__VA_ARGS__)
#else
#define SAY(s) std::puts(s)
#define SAY_STATUS(...) std::printf(__VA_ARGS__)
#endif
namespace {
struct Counter { unsigned freed=0; };
void release_buffer(void* opaque,uint8_t* data)
{
  ++static_cast<Counter*>(opaque)->freed;
  av_free(data);
}
struct Ref
{
  AVBufferRef* p=nullptr;
  ~Ref(){av_buffer_unref(&p);}
};
struct Frame
{
  AVFrame* p=av_frame_alloc();
  ~Frame(){av_frame_free(&p);}
};
struct State
{
  CDVDVideoCodecFFmpeg codec;
  ~State(){codec.Dispose();}
  bool cleared()const
  {
    return !codec.m_pFrame&&!codec.m_pDecodedFrame&&!codec.m_pFilterFrame&&
           !codec.m_pCodecContext&&!codec.m_pHardware&&!codec.m_pFilterGraph&&
           !codec.m_pFilterIn&&!codec.m_pFilterOut;
  }
};
bool attach(AVFrame* frame,Counter& counter)
{
  if(!frame)return false;
  auto* bytes=static_cast<uint8_t*>(av_mallocz(384+AV_INPUT_BUFFER_PADDING_SIZE));
  if(!bytes)return false;
  frame->buf[0]=av_buffer_create(bytes,384,release_buffer,&counter,0);
  if(!frame->buf[0]){av_free(bytes);return false;}
  frame->format=AV_PIX_FMT_YUV420P;frame->width=16;frame->height=16;frame->pts=7;
  frame->data[0]=bytes;frame->data[1]=bytes+256;frame->data[2]=bytes+320;
  frame->linesize[0]=16;frame->linesize[1]=8;frame->linesize[2]=8;
  return true;
}
bool graph(State& state)
{
  auto& c=state.codec;
  c.m_pFilterGraph=avfilter_graph_alloc();
  if(!c.m_pFilterGraph)return false;
  auto* source=avfilter_get_by_name("buffer");auto* sink=avfilter_get_by_name("buffersink");auto* nullf=avfilter_get_by_name("null");
  if(!source||!sink||!nullf)return false;
  AVFilterContext* middle=nullptr;
  const char* args="video_size=16x16:pix_fmt=0:time_base=1/25:pixel_aspect=1/1";
  return avfilter_graph_create_filter(&c.m_pFilterIn,source,"input",args,nullptr,c.m_pFilterGraph)>=0&&
         avfilter_graph_create_filter(&middle,nullf,"identity",nullptr,nullptr,c.m_pFilterGraph)>=0&&
         avfilter_graph_create_filter(&c.m_pFilterOut,sink,"output",nullptr,nullptr,c.m_pFilterGraph)>=0&&
         avfilter_link(c.m_pFilterIn,0,middle,0)>=0&&avfilter_link(middle,0,c.m_pFilterOut,0)>=0&&
         avfilter_graph_config(c.m_pFilterGraph,nullptr)>=0;
}
bool gate()
{
  if(avcodec_version()!=LIBAVCODEC_VERSION_INT||std::strncmp(av_version_info(),"6.0.1",5)!=0)return false;
  State empty;empty.codec.Dispose();empty.codec.Dispose();
  if(!empty.cleared())return false;
  SAY("KODI_WIIU_DISPOSE_EMPTY actual_ffmpeg601=1 fresh_idempotent=1 hardware_null=1");
  Counter output,decoded,filtered,queued;
  State s;Ref keep_output,keep_queued;
  auto& c=s.codec;
  const AVCodec* decoder=avcodec_find_decoder(AV_CODEC_ID_H264);
  if(!decoder)return false;
  c.m_pCodecContext=avcodec_alloc_context3(decoder);
  if(!c.m_pCodecContext||avcodec_open2(c.m_pCodecContext,decoder,nullptr)<0||!avcodec_is_open(c.m_pCodecContext))return false;
  c.m_pFrame=av_frame_alloc();c.m_pDecodedFrame=av_frame_alloc();c.m_pFilterFrame=av_frame_alloc();
  if(!attach(c.m_pFrame,output)||!attach(c.m_pDecodedFrame,decoded)||!attach(c.m_pFilterFrame,filtered)||
     !graph(s)||c.m_pHardware)return false;
  keep_output.p=av_buffer_ref(c.m_pFrame->buf[0]);
  Frame input;if(!attach(input.p,queued))return false;
  keep_queued.p=av_buffer_ref(input.p->buf[0]);
  if(!keep_output.p||!keep_queued.p||av_buffersrc_add_frame_flags(c.m_pFilterIn,input.p,0)<0||
     input.p->buf[0]||av_buffer_get_ref_count(keep_output.p)!=2||av_buffer_get_ref_count(keep_queued.p)<2||
     output.freed||decoded.freed||filtered.freed||queued.freed)return false;
  SAY("KODI_WIIU_DISPOSE_LIVE actual_h264_open=1 three_frames=1 filter_graph=1 queued_ref_moved=1");
  c.Dispose();
  if(!s.cleared()||output.freed||decoded.freed!=1||filtered.freed!=1||queued.freed||
     av_buffer_get_ref_count(keep_output.p)!=1||av_buffer_get_ref_count(keep_queued.p)!=1||
     !keep_output.p->data||!keep_queued.p->data)return false;
  SAY("KODI_WIIU_DISPOSE_RELEASE all_codec_pointers_null=1 decoded_filtered_freed_once=1 external_output_queued_retained=1");
  c.Dispose();if(!s.cleared()||decoded.freed!=1||filtered.freed!=1||output.freed||queued.freed)return false;
  av_buffer_unref(&keep_output.p);av_buffer_unref(&keep_queued.p);
  if(output.freed!=1||queued.freed!=1||decoded.freed!=1||filtered.freed!=1)return false;
  Counter partial;State incomplete;incomplete.codec.m_pDecodedFrame=av_frame_alloc();
  if(!attach(incomplete.codec.m_pDecodedFrame,partial))return false;
  incomplete.codec.Dispose();incomplete.codec.Dispose();
  if(!incomplete.cleared()||partial.freed!=1)return false;
  SAY("KODI_WIIU_DISPOSE_LIFETIME repeated_no_double_free=1 external_release_once=1 partial_allocation_cleanup=1");
  return true;
}
}
int main()
{
  #if defined(__WIIU__)
  WHBProcInit();
  #endif
  bool ok=!CServiceBroker::IsLoggingUp();
  if(ok)CServiceBroker::CreateLogging();
  if(ok)ok=CServiceBroker::IsLoggingUp()&&gate();
  if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
  spdlog::shutdown();
  if(ok)ok=!CServiceBroker::IsLoggingUp();
  SAY_STATUS("KODI_WIIU_DISPOSE_%s rc=%d (original bounded software Dispose)\n",ok?"PASS":"FAIL",ok?0:1);
  #if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  #endif
  return ok?0:1;
}
