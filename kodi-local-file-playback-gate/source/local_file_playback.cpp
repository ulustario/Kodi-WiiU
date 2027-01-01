// SPDX-License-Identifier: GPL-2.0-or-later
#include "local_file_playback.h"
#include "packet_bounds.h"
#if defined(__WIIU__)
#include <whb/sdcard.h>
#if defined(KODI_LOCAL_FILE_FAILURE_DIAG)
#include <coreinit/debug.h>
#endif
#endif
#include <sys/stat.h>
#include <unistd.h>
#include <cstdio>
#include <cerrno>
#include <cstring>
#include <deque>
#include <memory>
#include <new>
#include <cmath>
#include <string>
extern "C" {
#include <libavformat/avformat.h>
#include <libavutil/error.h>
#include <libavutil/mem.h>
#include <libavutil/mathematics.h>
}
#include "kodi_original_pool.inc"
#include "kodi_picture_original.h"
#include "ConversionMatrix.h"
namespace kodi_local_file_playback {
namespace {
// Solo il gate nativo abilita questi messaggi su errori dopo un frame valido.
// Il decoder di applicazione e il percorso host restano invariati.
#if defined(__WIIU__) && defined(KODI_LOCAL_FILE_FAILURE_DIAG)
#define SD_DIAG(s,...) do { if ((s).result.decoded>0) OSReport(__VA_ARGS__); } while(false)
unsigned hi64(uint64_t x){return static_cast<unsigned>(x>>32);}
unsigned lo64(uint64_t x){return static_cast<unsigned>(x);}
uint64_t double_bits(double x){uint64_t v=0;std::memcpy(&v,&x,sizeof(v));return v;}
#else
#define SD_DIAG(s,...) do {} while(false)
#endif
constexpr int64_t MAX_BYTES=16*1024*1024,MAX_US=10000000;
constexpr int MAX_W=1280,MAX_H=720,MAX_FRAMES=300,MAX_PACKET=1024*1024,IO_BUFFER=4096;
constexpr AVRational MICRO={1,AV_TIME_BASE};
static_assert(MAX_FRAMES*2==packet_bounds::MaxPacketCount&&MAX_PACKET==packet_bounds::MaxPacketBytes);
static_assert(AV_NOPTS_VALUE==INT64_MIN);
bool safe_relative(const char* path){
 if(!path)return false;
 const size_t n=strnlen(path,193);if(n<5||n>192||std::strcmp(path+n-4,".mp4"))return false;
 size_t begin=0;
 for(size_t i=0;i<=n;++i){
  if(i==n||path[i]=='/'){
   const size_t len=i-begin;if(!len||(len==1&&path[begin]=='.')||(len==2&&path[begin]=='.'&&path[begin+1]=='.'))return false;
   begin=i+1;continue;
  }
  const unsigned char c=path[i];
  if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='_'||c=='-'))return false;
 }
 return true;
}
#if defined(__WIIU__)
bool root_path(const char* root){
 if(!root)return false;
 const size_t n=strnlen(root,128);
 if(n<6||n>=128||std::strncmp(root,"/vol/",5)||root[n-1]=='/')return false;
 for(size_t i=5;i<n;++i){const char c=root[i];if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'))return false;}
 return true;
}
#endif
struct FileIo {
 std::FILE* file=nullptr;int64_t size=0;
 unsigned reads=0,seeks=0,sizes=0;uint64_t bytes=0;
 ~FileIo(){if(file)std::fclose(file);}
 bool close(){if(!file)return false;auto* p=file;file=nullptr;return std::fclose(p)==0;}
};
int read_packet(void* opaque,uint8_t* dst,int size){
 auto& f=*static_cast<FileIo*>(opaque);
 if(!f.file||size<=0||f.reads>=8192||f.bytes>=uint64_t(f.size)*8)return AVERROR(EIO);
 const long pos=std::ftell(f.file);if(pos<0||pos>f.size)return AVERROR(EIO);
 if(pos==f.size)return AVERROR_EOF;
 size_t n=static_cast<size_t>(size);if(n>size_t(f.size-pos))n=static_cast<size_t>(f.size-pos);
 const uint64_t remaining=uint64_t(f.size)*8-f.bytes;if(n>remaining)n=static_cast<size_t>(remaining);
 const size_t got=std::fread(dst,1,n,f.file);++f.reads;f.bytes+=got;
 if(!got)return std::feof(f.file)?AVERROR_EOF:AVERROR(EIO);
 return static_cast<int>(got);
}
int64_t seek_packet(void* opaque,int64_t offset,int whence){
 auto& f=*static_cast<FileIo*>(opaque);if(!f.file)return AVERROR(EIO);
 whence&=~AVSEEK_FORCE;if(whence==AVSEEK_SIZE){++f.sizes;return f.size;}
 if(f.seeks>=4096)return AVERROR(EIO);
 int64_t base=0;if(whence==SEEK_CUR){base=std::ftell(f.file);if(base<0)return AVERROR(EIO);}
 else if(whence==SEEK_END)base=f.size;else if(whence!=SEEK_SET)return AVERROR(EINVAL);
 if(offset< -base||offset>f.size-base)return AVERROR(EINVAL);
 const int64_t pos=base+offset;if(std::fseek(f.file,static_cast<long>(pos),SEEK_SET)!=0)return AVERROR(EIO);
 ++f.seeks;return pos;
}
struct Decoder {
 AVFormatContext* format=avformat_alloc_context();AVIOContext* io=nullptr;
 AVCodecContext* codec=nullptr;AVPacket* packet=av_packet_alloc();AVFrame* frame=av_frame_alloc();
 bool opened=false;
 ~Decoder(){close();}
 void close(){
  av_frame_free(&frame);av_packet_free(&packet);avcodec_free_context(&codec);
  if(format){if(opened)avformat_close_input(&format);else{avformat_free_context(format);format=nullptr;}}opened=false;
  if(io){av_freep(&io->buffer);avio_context_free(&io);}
 }
};
bool sdr(AVColorTransferCharacteristic trc){return trc==AVCOL_TRC_UNSPECIFIED||trc==AVCOL_TRC_BT709||trc==AVCOL_TRC_SMPTE170M||trc==AVCOL_TRC_GAMMA22||trc==AVCOL_TRC_GAMMA28;}
bool stream_bounds(AVFormatContext* format){
 if(!format||format->nb_streams!=1)return false;
 auto* s=format->streams[0];auto* p=s->codecpar;
 if(!p||p->codec_type!=AVMEDIA_TYPE_VIDEO||p->codec_id!=AV_CODEC_ID_H264||p->width<=0||p->height<=0||p->width>MAX_W||p->height>MAX_H||(p->width&1)||(p->height&1)||p->extradata_size<=0||p->extradata_size>65536||!p->extradata||!sdr(p->color_trc))return false;
 if(s->time_base.num<=0||s->time_base.den<=0||s->avg_frame_rate.num<=0||s->avg_frame_rate.den<=0||av_cmp_q(s->avg_frame_rate,AVRational{30,1})>0||s->duration<=0||s->nb_frames<=0||s->nb_frames>MAX_FRAMES)return false;
 const auto duration=av_rescale_q(s->duration,s->time_base,MICRO);return duration>0&&duration<=MAX_US;
}
void init(VideoPicture& p){p.Reset();p.m_originalColorPrimaries=AVCOL_PRI_UNSPECIFIED;p.pixelFormat=AV_PIX_FMT_NONE;p.displayMetadata={};p.lightMetadata={};}
uint32_t crc(const uint8_t* p,int stride,int w,int h){
 uint32_t v=UINT32_C(0xffffffff);for(int y=0;y<h;++y){for(int x=0;x<w;++x){v^=p[x];for(unsigned b=0;b<8;++b)v=(v>>1)^((v&1)?UINT32_C(0xedb88320):0);}p+=stride;}return v^UINT32_C(0xffffffff);
}
bool view_buffer(CVideoBuffer* b,DecodedFrameView& view){
 if(!b||b->GetFormat()!=AV_PIX_FMT_YUV420P)return false;
 uint8_t* src[YuvImage::MAX_PLANES]{};int stride[YuvImage::MAX_PLANES]{};b->GetPlanes(src);b->GetStrides(stride);
 for(int i=0;i<3;++i){const int w=i?view.width/2:view.width,h=i?view.height/2:view.height;if(!src[i]||stride[i]<w)return false;view.plane[i]=src[i];view.stride[i]=stride[i];view.crc[i]=crc(src[i],stride[i],w,h);}return true;
}
bool matrix(VideoPicture& p,DecodedFrameView& view){
 auto space=p.color_space;if(space==AVCOL_SPC_UNSPECIFIED)space=(p.iWidth>1024||p.iHeight>=600)?AVCOL_SPC_BT709:AVCOL_SPC_BT470BG;
 if(space!=AVCOL_SPC_BT470BG&&space!=AVCOL_SPC_SMPTE170M&&space!=AVCOL_SPC_BT709)return false;
 view.source_color_space=space;view.full_range=p.color_range;CConvertMatrix m;
 m.SetSourceColorSpace(space).SetSourceBitDepth(p.colorBits).SetSourceLimitedRange(!p.color_range).SetSourceTextureBitDepth(8).SetDestinationContrast(1).SetDestinationBlack(0).SetDestinationLimitedRange(false);
 auto v=m.GetYuvMat();std::memcpy(view.yuv_to_rgb,v.ToRaw(),sizeof(view.yuv_to_rgb));for(float x:view.yuv_to_rgb)if(!std::isfinite(x))return false;return true;
}
struct State {
 FilePlaybackResult result;Presenter callback;void* context;
 std::shared_ptr<CVideoBufferPoolFFmpeg> pool=std::make_shared<CVideoBufferPoolFFmpeg>();
 CDataCacheCore cache;CProcessInfo process;CDVDVideoCodecFFmpeg common;VideoPicture held;
 int first_id=-1,other_id=-1,first_w=0,first_h=0;uint32_t first_crc[3]{};int64_t last_pts=-1;
 bool stopped=false,presenter_failed=false;
 State(Presenter cb,void* c):callback(cb),context(c),process(&cache),common(process){init(held);process.SetVideoDAR(0);}
};
int accept_frame(State& s,AVCodecContext* ctx,const AVCodecParameters* par,AVFrame* frame,int64_t pending_dts){
 if(!frame||!frame->buf[0]||frame->format!=AV_PIX_FMT_YUV420P||frame->width!=par->width||frame->height!=par->height||frame->interlaced_frame||!sdr(frame->color_trc)||s.result.decoded>=MAX_FRAMES||frame->duration<=0||frame->duration>MAX_US){
  SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=accept_frame decoded=%u frame=%u buf=%u fmt=%d width=%d height=%d expected=%dx%d interlaced=%d trc=%d\n",s.result.decoded,static_cast<unsigned>(frame!=nullptr),static_cast<unsigned>(frame&&frame->buf[0]),frame?frame->format:-1,frame?frame->width:-1,frame?frame->height:-1,par->width,par->height,frame?frame->interlaced_frame:-1,frame?static_cast<int>(frame->color_trc):-1);
  SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=accept_frame_duration bits=%08x:%08x\n",hi64(frame?static_cast<uint64_t>(frame->duration):0),lo64(frame?static_cast<uint64_t>(frame->duration):0));
  return AVERROR_INVALIDDATA;
 }
 const int64_t duration=frame->duration;VideoPicture p,ref;init(p);init(ref);
 s.common.m_pFrame=frame;s.common.m_pCodecContext=ctx;
 auto& h=s.common.m_hints;h.colorPrimaries=par->color_primaries;h.colorTransferCharacteristic=par->color_trc;h.colorSpace=par->color_space;h.colorRange=par->color_range;h.hdrType=StreamHdrType::HDR_TYPE_NONE;
 s.common.m_dts=pending_dts==AV_NOPTS_VALUE?static_cast<double>(DVD_NOPTS_VALUE):static_cast<double>(pending_dts);
 if(!s.common.GetPictureCommon(&p)||p.iWidth!=static_cast<unsigned>(par->width)||p.iHeight!=static_cast<unsigned>(par->height)||p.iDisplayWidth!=static_cast<unsigned>(par->width)||p.iDisplayHeight!=static_cast<unsigned>(par->height)||p.colorBits!=8||p.hdrType!=StreamHdrType::HDR_TYPE_NONE||p.hasDisplayMetadata||p.hasLightMetadata||p.qp_table||p.pts<=s.last_pts||p.pts<0||p.pts>MAX_US-duration){
  SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=picture size=%ux%u display=%ux%u bits=%u hdr=%d metadata=%u/%u qp=%u\n",p.iWidth,p.iHeight,p.iDisplayWidth,p.iDisplayHeight,static_cast<unsigned>(p.colorBits),static_cast<int>(p.hdrType),static_cast<unsigned>(p.hasDisplayMetadata),static_cast<unsigned>(p.hasLightMetadata),static_cast<unsigned>(p.qp_table!=nullptr));
  SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=picture_pts bits=%08x:%08x last=%08x:%08x duration=%08x:%08x\n",hi64(double_bits(p.pts)),lo64(double_bits(p.pts)),hi64(static_cast<uint64_t>(s.last_pts)),lo64(static_cast<uint64_t>(s.last_pts)),hi64(static_cast<uint64_t>(duration)),lo64(static_cast<uint64_t>(duration)));
  av_freep(&p.qp_table);return AVERROR_INVALIDDATA;
 }
 auto* b=static_cast<CVideoBufferFFmpeg*>(s.pool->Get());if(!b)return AVERROR(ENOMEM);const int id=b->GetId();p.videoBuffer=b;b->SetRef(frame);
 if(frame->buf[0]||frame->data[0]||frame->opaque_ref){SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=avframe_move\n");return AVERROR_INVALIDDATA;}
 ref.CopyRef(p);p.Reset();if(p.videoBuffer||ref.videoBuffer!=b){SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=picture_copy\n");return AVERROR_INVALIDDATA;}
 DecodedFrameView v{};v.index=s.result.decoded;v.width=par->width;v.height=par->height;v.format=kodi_local_playback::PixelFormat::YUV420P;v.pts_us=static_cast<int64_t>(ref.pts);v.duration_us=duration;
 if(!view_buffer(ref.videoBuffer,v)||!matrix(ref,v)){SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=buffer_or_matrix\n");return AVERROR_INVALIDDATA;}
 if(!v.index){s.first_id=id;s.held.CopyRef(ref);s.first_w=v.width;s.first_h=v.height;std::memcpy(s.first_crc,v.crc,sizeof(s.first_crc));}
 else{if(id==s.first_id){SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=pool_id id=%d\n",id);return AVERROR_INVALIDDATA;}if(id==s.other_id)++s.result.reused;s.other_id=id;}
 s.last_pts=v.pts_us;++s.result.decoded;
 PresentDecision choice;
 try{choice=s.callback(s.context,v);}catch(...){s.presenter_failed=true;return AVERROR_EXTERNAL;}
 if(choice==PresentDecision::Stop){s.stopped=true;return AVERROR_EXIT;}
 if(choice!=PresentDecision::Continue){s.presenter_failed=true;return AVERROR_EXTERNAL;}
 ++s.result.presented;ref.Reset();return 0;
}
int drain(State& s,Decoder& d,const AVCodecParameters* p,int64_t pending){
 for(unsigned n=0;n<=MAX_FRAMES;++n){
  const int rc=avcodec_receive_frame(d.codec,d.frame);if(rc<0){if(rc!=AVERROR(EAGAIN)&&rc!=AVERROR_EOF)SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=receive_frame rc=%d\n",rc);return rc;}
  int r;try{r=accept_frame(s,d.codec,p,d.frame,pending);}catch(const std::bad_alloc&){r=AVERROR(ENOMEM);}catch(...){r=AVERROR_EXTERNAL;}
  if(r<0)return r;
  pending=AV_NOPTS_VALUE;
 }
 return AVERROR_INVALIDDATA;
}
int send(State& s,Decoder& d,const AVCodecParameters* p,AVPacket* packet){
 const int64_t pts=packet?packet->dts:AV_NOPTS_VALUE;
 for(unsigned trial=0;trial<32;++trial){
  int rc=avcodec_send_packet(d.codec,packet);
  if(rc==AVERROR(EAGAIN)){const unsigned count=s.result.decoded;rc=drain(s,d,p,pts);if(rc!=AVERROR(EAGAIN))return rc;if(s.result.decoded==count){SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=send_eagain_no_progress count=%u\n",count);return AVERROR_INVALIDDATA;}continue;}
  if(rc<0){SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=send_packet rc=%d flush=%u\n",rc,static_cast<unsigned>(packet==nullptr));return rc;}
  return drain(s,d,p,pts);
 }
 return AVERROR_INVALIDDATA;
}
int decode(State& s,FileIo& io,Decoder& d,bool& unsupported){
 unsupported=false;
 if(!d.format||!d.packet||!d.frame)return AVERROR(ENOMEM);
 uint8_t* buffer=static_cast<uint8_t*>(av_malloc(IO_BUFFER));if(!buffer)return AVERROR(ENOMEM);
 d.io=avio_alloc_context(buffer,IO_BUFFER,0,&io,read_packet,nullptr,seek_packet);if(!d.io){av_free(buffer);return AVERROR(ENOMEM);}
 d.format->pb=d.io;d.format->flags|=AVFMT_FLAG_CUSTOM_IO;d.format->probesize=2*1024*1024;d.format->max_analyze_duration=1000000;d.format->max_streams=1;
 const AVInputFormat* mov=av_find_input_format("mov");if(!mov)return AVERROR_DEMUXER_NOT_FOUND;
 int rc=avformat_open_input(&d.format,nullptr,mov,nullptr);if(rc<0){unsupported=true;return rc;}d.opened=true;
 if(!stream_bounds(d.format)){unsupported=true;return AVERROR_INVALIDDATA;}
 // Per MOV con metadata espliciti non avviare decoder impliciti di find_stream_info.
 // Il decoder esplicito riceve max_pixels prima di ogni packet.
 auto* stream=d.format->streams[0];auto* p=stream->codecpar;const AVCodec* codec=avcodec_find_decoder_by_name("h264");if(!codec)return AVERROR_DECODER_NOT_FOUND;
 d.codec=avcodec_alloc_context3(codec);if(!d.codec)return AVERROR(ENOMEM);rc=avcodec_parameters_to_context(d.codec,p);if(rc<0)return rc;
 d.codec->max_pixels=MAX_W*MAX_H;d.codec->thread_count=1;d.codec->pkt_timebase=MICRO;
 rc=avcodec_open2(d.codec,codec,nullptr);if(rc<0)return rc;
 unsigned packets=0;
 while((rc=av_read_frame(d.format,d.packet))>=0){
  ++packets;
  const std::uint32_t input_mask=packet_bounds::InputMask(packets,d.packet->stream_index,d.packet->size,d.packet->data!=nullptr,d.packet->pts,d.packet->dts,d.packet->duration);
  if(input_mask!=0){
   SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=packet_input mask=%02x packets=%u stream=%d size=%d data=%u\n",static_cast<unsigned>(input_mask),packets,d.packet->stream_index,d.packet->size,static_cast<unsigned>(d.packet->data!=nullptr));
   SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=packet_input_ts pts=%08x:%08x dts=%08x:%08x duration=%08x:%08x\n",hi64(static_cast<uint64_t>(d.packet->pts)),lo64(static_cast<uint64_t>(d.packet->pts)),hi64(static_cast<uint64_t>(d.packet->dts)),lo64(static_cast<uint64_t>(d.packet->dts)),hi64(static_cast<uint64_t>(d.packet->duration)),lo64(static_cast<uint64_t>(d.packet->duration)));
   return AVERROR_INVALIDDATA;
  }
  av_packet_rescale_ts(d.packet,stream->time_base,MICRO);
  if(d.packet->pts<0||d.packet->pts>MAX_US||d.packet->dts< -MAX_US||d.packet->dts>MAX_US||d.packet->duration<=0||d.packet->duration>MAX_US){
   SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=packet_rescale packets=%u pts=%08x:%08x dts=%08x:%08x duration=%08x:%08x\n",packets,hi64(static_cast<uint64_t>(d.packet->pts)),lo64(static_cast<uint64_t>(d.packet->pts)),hi64(static_cast<uint64_t>(d.packet->dts)),lo64(static_cast<uint64_t>(d.packet->dts)),hi64(static_cast<uint64_t>(d.packet->duration)),lo64(static_cast<uint64_t>(d.packet->duration)));
   return AVERROR_INVALIDDATA;
  }
  rc=send(s,d,p,d.packet);av_packet_unref(d.packet);if(rc!=AVERROR(EAGAIN)){if(rc==AVERROR_INVALIDDATA)SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=packet_send_invalid packets=%u decoded=%u rc=%d\n",packets,s.result.decoded,rc);return rc;}
 }
 if(rc!=AVERROR_EOF){SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=demux_read rc=%d packets=%u decoded=%u read=%u seek=%u size=%u\n",rc,packets,s.result.decoded,io.reads,io.seeks,io.sizes);return rc;}
 rc=send(s,d,p,nullptr);
 if(rc!=AVERROR_EOF||s.result.decoded!=static_cast<unsigned>(stream->nb_frames)){
  SD_DIAG(s,"KODI_WIIU_LOCAL_FILE_DIAG stage=flush rc=%d packets=%u decoded=%u nb_frames=%08x:%08x\n",rc,packets,s.result.decoded,hi64(static_cast<uint64_t>(stream->nb_frames)),lo64(static_cast<uint64_t>(stream->nb_frames)));
  return rc<0&&rc!=AVERROR_EOF?rc:AVERROR_INVALIDDATA;
 }
 return 0;
}

FilePlaybackResult play_path(const std::string& path,Presenter callback,void* context){
 FilePlaybackResult fail;
 FileIo io;io.file=std::fopen(path.c_str(),"rb");
 if(!io.file){fail.status=FileStatus::FileOpenError;fail.ffmpeg_rc=AVERROR(errno?errno:EIO);return fail;}
 fail.file_opened=true;struct stat st{};if(fstat(fileno(io.file),&st)!=0||!S_ISREG(st.st_mode)||st.st_size<32||st.st_size>MAX_BYTES){fail.status=FileStatus::FileBounds;fail.file_bytes=st.st_size>0?static_cast<uint64_t>(st.st_size):0;fail.file_closed=io.close();fail.ffmpeg_rc=AVERROR_INVALIDDATA;return fail;}
 io.size=st.st_size;
 if(seek_packet(&io,0,SEEK_END)!=io.size||std::ftell(io.file)!=io.size||seek_packet(&io,0,SEEK_SET)!=0){fail.status=FileStatus::FileBounds;fail.file_bytes=io.size;fail.file_closed=io.close();fail.ffmpeg_rc=AVERROR(EIO);return fail;}
 State s(callback,context);Decoder d;s.result.file_opened=true;s.result.file_bytes=io.size;std::weak_ptr<IVideoBufferPool> weak=s.pool;
 bool unsupported=false;int rc=decode(s,io,d,unsupported);
 d.close();s.common.m_pFrame=nullptr;s.common.m_pCodecContext=nullptr;
 DecodedFrameView first{};first.width=s.first_w;first.height=s.first_h;
 s.result.held_after_decoder_close=s.held.videoBuffer&&view_buffer(s.held.videoBuffer,first)&&std::memcmp(first.crc,s.first_crc,sizeof(s.first_crc))==0;
 s.pool.reset();const bool alive=!weak.expired();s.held.Reset();s.result.pool_released=alive&&weak.expired();
 s.result.file_closed=io.close();s.result.read_calls=io.reads;s.result.seek_calls=io.seeks;s.result.size_queries=io.sizes;s.result.bytes_read=io.bytes;s.result.ffmpeg_rc=rc;
 if(s.result.file_closed&&s.result.held_after_decoder_close&&s.result.pool_released){
  if(rc==0&&s.result.decoded&&s.result.presented==s.result.decoded)s.result.status=FileStatus::Complete;
  else if(rc==AVERROR_EXIT&&s.stopped)s.result.status=FileStatus::Stopped;
 }
 if(s.presenter_failed)s.result.status=FileStatus::PresenterError;else if(unsupported)s.result.status=FileStatus::Unsupported;
 return s.result;
}
FilePlaybackResult rejected(FileStatus status){FilePlaybackResult r;r.status=status;r.ffmpeg_rc=AVERROR(EINVAL);return r;}
}
#if defined(__WIIU__)
FilePlaybackResult PlayMountedSdFile(const char* relative,Presenter callback,void* context){
 if(!callback||!safe_relative(relative))return rejected(FileStatus::InvalidPath);
 const char* root=WHBGetSdCardMountPath();if(!root_path(root))return rejected(FileStatus::NotMounted);
 return play_path(std::string("fs:")+root+"/"+relative,callback,context);
}
#else
FilePlaybackResult PlayHostDirectoryFile(const char* fixture_dir,const char* relative,Presenter callback,void* context){
 if(!callback||!safe_relative(relative)||!fixture_dir||fixture_dir[0]!='/')return rejected(FileStatus::InvalidPath);
 return play_path(std::string(fixture_dir)+"/"+relative,callback,context);
}
#endif
}
