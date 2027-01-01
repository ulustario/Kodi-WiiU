/* Metadata codec software: metodi originali e lock autentici, fixture sintetica. */
#include "kodi_metadata_original.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
extern "C" {
#include <libavutil/pixdesc.h>
#include <libavutil/avutil.h>
}
#include "fixture_h264.h"
#include <atomic>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <thread>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
#define SAY(s) OSReport("%s\n",s)
#define SAY_STATUS(...) OSReport(__VA_ARGS__)
#else
#define SAY(s) std::puts(s)
#define SAY_STATUS(...) std::printf(__VA_ARGS__)
#endif
static_assert(LIBAVCODEC_VERSION_INT==AV_VERSION_INT(60,3,100),"FFmpeg 6.0.1 required");
namespace {
struct State {
 AVCodecContext* context=nullptr;
 AVPacket* packet=av_packet_alloc();
 AVFrame* frame=av_frame_alloc();
 ~State(){ av_frame_free(&frame);av_packet_free(&packet);avcodec_free_context(&context); }
};
uint32_t crc_plane(const uint8_t* p,int stride,int width,int height) {
 uint32_t crc=UINT32_C(0xffffffff);
 for(int y=0;y<height;++y) {for(int x=0;x<width;++x) {crc^=p[x];for(unsigned bit=0;bit<8;++bit) crc=(crc>>1)^((crc&1)?UINT32_C(0xedb88320):0);}p+=stride;}
 return crc^UINT32_C(0xffffffff);
}
bool valid(CProcessInfo& info,CDataCacheCore& cache,int width,int height,const char* pix) {
 int w=-1,h=-1;info.GetVideoDimensions(w,h);
 return w==width&&h==height&&cache.GetVideoWidth()==width&&cache.GetVideoHeight()==height&&info.GetVideoPixelFormat()==pix&&cache.GetVideoPixelFormat()==pix;
}
bool gate() {
 if(avcodec_version()!=LIBAVCODEC_VERSION_INT||std::strncmp(av_version_info(),"6.0.1",5)!=0)return false;
 State s; auto* decoder=avcodec_find_decoder(AV_CODEC_ID_H264);if(!decoder||!s.frame||!s.packet)return false;
 s.context=avcodec_alloc_context3(decoder);if(!s.context||avcodec_open2(s.context,decoder,nullptr)<0||!avcodec_is_open(s.context))return false;
 // Primo access unit delimitato da AUD nella fixture esatta.
 size_t end=0;
 for(size_t i=5;i+4<sizeof(fixture_h264);++i) if(!fixture_h264[i]&&!fixture_h264[i+1]&&!fixture_h264[i+2]&&fixture_h264[i+3]==1&&fixture_h264[i+4]==9){end=i;break;}
 if(end!=419||av_new_packet(s.packet,static_cast<int>(end))<0)return false;
 std::memcpy(s.packet->data,fixture_h264,end);
 if(avcodec_send_packet(s.context,s.packet)<0)return false;
 int rc=avcodec_receive_frame(s.context,s.frame);
 if(rc==AVERROR(EAGAIN)){if(avcodec_send_packet(s.context,nullptr)<0)return false;rc=avcodec_receive_frame(s.context,s.frame);}
 if(rc<0||s.frame->width!=96||s.frame->height!=48||s.frame->format!=AV_PIX_FMT_YUV420P)return false;
 for(int i=0;i<3;++i)if(!s.frame->data[i]||crc_plane(s.frame->data[i],s.frame->linesize[i],i?48:96,i?24:48)!=fixture_crc[0][i])return false;
 const char* pix=av_get_pix_fmt_name(static_cast<AVPixelFormat>(s.frame->format));if(!pix||std::strcmp(pix,"yuv420p"))return false;
 SAY("KODI_WIIU_METADATA_DECODE actual_ffmpeg601=1 h264_open=1 frame=96x48 yuv420p=1 crc3=1");
 CDataCacheCore cache;CProcessInfo info(&cache);CDVDVideoCodecFFmpeg codec(info);codec.m_pCodecContext=s.context;
 cache.SetVideoDecoderName("cache_old",true);info.SetVideoDecoderName("local_old",true);
 cache.SetVideoDecoderName("cache_distinct",true);codec.UpdateName();
 if(std::strcmp(codec.GetName(),"ff-h264")||codec.GetHWAccel()||info.IsVideoHwDecoder()||cache.IsVideoHwDecoder()||info.GetVideoDecoderName()!="ff-h264"||cache.GetVideoDecoderName()!="ff-h264")return false;
 SAY("KODI_WIIU_METADATA_NAME original_update=1 ff_h264=1 hardware_null=1 process_cache_propagation=1");
 info.SetVideoDimensions(s.frame->width,s.frame->height);info.SetVideoPixelFormat(pix);
 if(!valid(info,cache,96,48,"yuv420p"))return false;
 cache.SetVideoDimensions(2,3);cache.SetVideoPixelFormat("cache_different");int w=0,h=0;info.GetVideoDimensions(w,h);
 if(w!=96||h!=48||info.GetVideoPixelFormat()!="yuv420p")return false;
 info.SetVideoDimensions(96,48);info.SetVideoPixelFormat(pix);if(!valid(info,cache,96,48,"yuv420p"))return false;
 SAY("KODI_WIIU_METADATA_PROPERTIES decoded_dimensions=1 decoded_pixel_format=1 cache_independent=1 repropagation=1");
 CProcessInfo local(nullptr);CDVDVideoCodecFFmpeg isolated(local);isolated.m_pCodecContext=s.context;isolated.UpdateName();local.SetVideoDimensions(96,48);local.SetVideoPixelFormat(pix);local.GetVideoDimensions(w,h);
 if(w!=96||h!=48||local.GetVideoPixelFormat()!="yuv420p"||local.IsVideoHwDecoder()||local.GetVideoDecoderName()!="ff-h264"||isolated.GetHWAccel())return false;
 SAY("KODI_WIIU_METADATA_NO_CACHE original_null_branch=1 local_metadata=1 hardware_null=1");
 std::atomic<bool> start{false},done{false},good{true};std::atomic<unsigned> samples{0};
 std::thread reader([&]{start.store(true);do {int a,b;info.GetVideoDimensions(a,b);if(!((a==96&&b==48)||(a==192&&b==96)))good.store(false);auto fmt=info.GetVideoPixelFormat();if(fmt!="yuv420p"&&fmt!="nv12")good.store(false);auto name=cache.GetVideoDecoderName();if(name!="ff-h264")good.store(false);++samples;}while(!done.load());});
 while(!start.load())std::this_thread::yield();
 for(unsigned i=0;i<512;++i){const bool alternate=(i&1)!=0;info.SetVideoDimensions(alternate?96:192,alternate?48:96);info.SetVideoPixelFormat(alternate?"yuv420p":"nv12");}
 done.store(true);reader.join();
 if(!good.load()||!samples.load()||!valid(info,cache,96,48,"yuv420p"))return false;
 SAY("KODI_WIIU_METADATA_LOCKS actual_recursive_mutex=1 thread_reader_writer=1 paired_dimensions=1 final_cache_coherent=1");
 return true;
}
}
int main() {
#if defined(__WIIU__)
 WHBProcInit();
#endif
 bool ok=!CServiceBroker::IsLoggingUp();if(ok)CServiceBroker::CreateLogging();if(ok)ok=CServiceBroker::IsLoggingUp()&&gate();
 if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
 spdlog::shutdown();
 if(ok)ok=!CServiceBroker::IsLoggingUp();
 SAY_STATUS("KODI_WIIU_METADATA_%s rc=%d (bounded original software metadata)\n",ok?"PASS":"FAIL",ok?0:1);
#if defined(__WIIU__)
 WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
#endif
 return ok?0:1;
}
