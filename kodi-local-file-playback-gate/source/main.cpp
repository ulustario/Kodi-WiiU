// SPDX-License-Identifier: GPL-2.0-or-later
#include "local_file_playback.h"
#if defined(__WIIU__)
#include "../tests/packet_bounds_vectors.h"
#endif
#include "fixture_h264.h"
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cerrno>
#include <stdexcept>
#include <initializer_list>
extern "C" {
#include <libavutil/pixfmt.h>
#include <libavutil/error.h>
}
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <whb/sdcard.h>
#define SAY(s) OSReport("%s\n",s)
#define OUT(...) OSReport(__VA_ARGS__)
#else
#define SAY(s) std::puts(s)
#define OUT(...) std::printf(__VA_ARGS__)
#endif
namespace {
using namespace kodi_local_file_playback;
using kodi_local_playback::PixelFormat;
struct Control {unsigned callbacks=0;unsigned stop_at=99,fail_at=99,throw_at=99;bool ok=true,verbose=false;};
bool color(const DecodedFrameView& f,int x,int y) {
 const double Y=f.plane[0][y*f.stride[0]+x],U=f.plane[1][(y/2)*f.stride[1]+x/2],V=f.plane[2][(y/2)*f.stride[2]+x/2];
 const double yf=f.full_range?Y/255.0:(Y-16.0)/219.0;
 const double cb=f.full_range?U/255.0-0.5:(U-128.0)/224.0;
 const double cr=f.full_range?V/255.0-0.5:(V-128.0)/224.0;
 const double kr=f.source_color_space==AVCOL_SPC_BT709?0.2126:0.299,kb=f.source_color_space==AVCOL_SPC_BT709?0.0722:0.114;
 const double R=yf+2*(1-kr)*cr,B=yf+2*(1-kb)*cb,G=(yf-kr*R-kb*B)/(1-kr-kb);
 const double input[]={Y/255.0,U/255.0,V/255.0,1.0},want[]={R,G,B,1};
 for(unsigned row=0;row<4;++row){double actual=0;for(unsigned c=0;c<4;++c)actual+=f.yuv_to_rgb[c*4+row]*input[c];if(std::abs(actual-want[row])>0.0001)return false;}
 return true;
}

PresentDecision present(void* opaque,const DecodedFrameView& f){
 auto& c=*static_cast<Control*>(opaque);const unsigned i=c.callbacks++;
 if(i!=f.index||i>=FIXTURE_FRAMES||f.width!=96||f.height!=48||f.format!=PixelFormat::YUV420P||f.pts_us!=int64_t(i)*40000||f.duration_us!=40000||f.source_color_space!=AVCOL_SPC_BT470BG||f.full_range||!f.plane[0]||!f.plane[1]||!f.plane[2]||f.stride[0]<96||f.stride[1]<48||f.stride[2]<48){
  OUT("KODI_WIIU_LOCAL_FILE_DIAG metadata cb=%u idx=%u size=%dx%d fmt=%d pts=%lld duration=%lld space=%d full=%u\n",i,f.index,f.width,f.height,static_cast<int>(f.format),(long long)f.pts_us,(long long)f.duration_us,f.source_color_space,static_cast<unsigned>(f.full_range));
  OUT("KODI_WIIU_LOCAL_FILE_DIAG planes present=%u/%u/%u stride=%d/%d/%d\n",static_cast<unsigned>(f.plane[0]!=nullptr),static_cast<unsigned>(f.plane[1]!=nullptr),static_cast<unsigned>(f.plane[2]!=nullptr),f.stride[0],f.stride[1],f.stride[2]);
  c.ok=false;return PresentDecision::Failed;
 }
 for(unsigned k=0;k<3;++k)if(f.crc[k]!=fixture_crc[i][k]){
  OUT("KODI_WIIU_LOCAL_FILE_DIAG crc idx=%u plane=%u actual=%08x expected=%08x\n",i,k,(unsigned)f.crc[k],(unsigned)fixture_crc[i][k]);c.ok=false;return PresentDecision::Failed;
 }
 for(int y=0;y<f.height;++y)for(int x=0;x<f.width;++x)if(!color(f,x,y)){
  OUT("KODI_WIIU_LOCAL_FILE_DIAG matrix idx=%u x=%d y=%d\n",i,x,y);c.ok=false;return PresentDecision::Failed;
 }
 if(i==c.throw_at)throw std::runtime_error("diagnostic presenter");
 if(i==c.fail_at)return PresentDecision::Failed;
 if(i==c.stop_at)return PresentDecision::Stop;
 if(c.verbose)OUT("KODI_WIIU_LOCAL_FILE_FRAME index=%u pts_us=%lld crc=%08x/%08x/%08x matrix=1\n",i,(long long)f.pts_us,(unsigned)f.crc[0],(unsigned)f.crc[1],(unsigned)f.crc[2]);
 return PresentDecision::Continue;
}
FilePlaybackResult play(const char* root,const char* path,Presenter callback,void* context){
#if defined(__WIIU__)
 (void)root;return PlayMountedSdFile(path,callback,context);
#else
 return PlayHostDirectoryFile(root,path,callback,context);
#endif
}
bool ownership(const FilePlaybackResult& r){return r.file_opened&&r.file_closed&&r.held_after_decoder_close&&r.pool_released&&r.file_bytes==10061&&r.read_calls>0&&r.seek_calls>=2&&r.size_queries>0&&r.bytes_read>0;}
bool gate(const char* root){
 Control c;c.verbose=true;auto r=play(root,"sample.mp4",present,&c);
 if(!c.ok||c.callbacks!=8||r.status!=FileStatus::Complete||r.decoded!=8||r.presented!=8||r.reused!=6||r.ffmpeg_rc!=0||!ownership(r)){
  OUT("KODI_WIIU_LOCAL_FILE_DIAG result cb_ok=%u callbacks=%u status=%d decoded=%u presented=%u reused=%u rc=%d\n",static_cast<unsigned>(c.ok),c.callbacks,static_cast<int>(r.status),r.decoded,r.presented,r.reused,r.ffmpeg_rc);
  OUT("KODI_WIIU_LOCAL_FILE_DIAG ownership opened=%u closed=%u held=%u released=%u bytes=%08x:%08x read=%u seek=%u size=%u\n",static_cast<unsigned>(r.file_opened),static_cast<unsigned>(r.file_closed),static_cast<unsigned>(r.held_after_decoder_close),static_cast<unsigned>(r.pool_released),static_cast<unsigned>(r.file_bytes>>32),static_cast<unsigned>(r.file_bytes),r.read_calls,r.seek_calls,r.size_queries);
  return false;
 }
 SAY("KODI_WIIU_LOCAL_FILE_COMPLETE bytes=10061 decoded=8 callback_presented=8 actual_read_seek_size=1 file_closed=1 held_released=1 reuse=6");
 Control stop;stop.stop_at=3;r=play(root,"sample.mp4",present,&stop);
 if(!stop.ok||stop.callbacks!=4||r.status!=FileStatus::Stopped||r.decoded!=4||r.presented!=3||r.ffmpeg_rc!=AVERROR_EXIT||!ownership(r))return false;
 SAY("KODI_WIIU_LOCAL_FILE_STOP decoded=4 presented=3 immediate_stop=1 file_closed=1 pool_released=1");
 Control failed;failed.fail_at=2;r=play(root,"sample.mp4",present,&failed);
 if(!failed.ok||failed.callbacks!=3||r.status!=FileStatus::PresenterError||r.decoded!=3||r.presented!=2||r.ffmpeg_rc!=AVERROR_EXTERNAL||!ownership(r))return false;
 Control thrown;thrown.throw_at=1;r=play(root,"sample.mp4",present,&thrown);
 if(!thrown.ok||thrown.callbacks!=2||r.status!=FileStatus::PresenterError||r.decoded!=2||r.presented!=1||r.ffmpeg_rc!=AVERROR_EXTERNAL||!ownership(r))return false;
 SAY("KODI_WIIU_LOCAL_FILE_PRESENTER fail_return=1 caught_exception=1 file_closed_twice=1 pool_released_twice=1");
 Control reject;
 for(const char* path:{"../sample.mp4","/sample.mp4","foo//sample.mp4","foo/../sample.mp4","http:sample.mp4","sample.mkv","foo\\sample.mp4",".",""}){
  r=play(root,path,present,&reject);if(r.status!=FileStatus::InvalidPath||r.file_opened||r.decoded)return false;
 }
 r=play(root,"sample.mp4",nullptr,nullptr);if(r.status!=FileStatus::InvalidPath||r.file_opened)return false;
 r=play(root,"missing.mp4",present,&reject);if(r.status!=FileStatus::FileOpenError||r.file_opened||r.decoded)return false;
 SAY("KODI_WIIU_LOCAL_FILE_PATH nine_unsafe=1 null_presenter=1 missing=1 no_decode=1");
 r=play(root,"tiny.mp4",present,&reject);if(r.status!=FileStatus::FileBounds||!r.file_opened||!r.file_closed||r.file_bytes!=4||r.decoded)return false;
 r=play(root,"oversize.mp4",present,&reject);if(r.status!=FileStatus::FileBounds||!r.file_opened||!r.file_closed||r.file_bytes!=16777217||r.decoded)return false;
 r=play(root,"malformed.mp4",present,&reject);if(r.status!=FileStatus::Unsupported||!r.file_opened||!r.file_closed||r.file_bytes!=64||r.decoded||reject.callbacks)return false;
 SAY("KODI_WIIU_LOCAL_FILE_BOUNDS tiny=1 oversize=1 malformed=1 actual_close=3 no_decode=1");
 Control recover;r=play(root,"sample.mp4",present,&recover);
 if(!recover.ok||recover.callbacks!=8||r.status!=FileStatus::Complete||!ownership(r))return false;
 SAY("KODI_WIIU_LOCAL_FILE_RECOVER fresh_file_decode=8 file_closed=1 pool_released=1");
 return true;
}
}
#if defined(__WIIU__)
int main(){WHBProcInit();const auto bounds=kodi_local_file_playback::packet_bounds_test::Run();
 if(!bounds.ok){OUT("KODI_WIIU_LOCAL_FILE_DIAG packet_bounds_test checks=%u mask=%u want=%u\n",bounds.checks,bounds.actual,bounds.expected);SAY("KODI_WIIU_LOCAL_FILE_FAIL rc=1 (bounded local file)");WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();return 1;}
 bool mounted=WHBMountSdCard();bool ok=false;
 if(mounted){const char* path=WHBGetSdCardMountPath();if(path&&std::strncmp(path,"/vol/",5)==0){SAY("KODI_WIIU_LOCAL_FILE_SD_MOUNT real_whb_mount=1");ok=gate(nullptr);}bool unmounted=WHBUnmountSdCard();ok=ok&&unmounted;if(unmounted)SAY("KODI_WIIU_LOCAL_FILE_SD_UNMOUNT real_whb_unmount=1");}
 OUT("KODI_WIIU_LOCAL_FILE_%s rc=%d (bounded local file)\n",ok?"PASS":"FAIL",ok?0:1);WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();return ok?0:1;}
#else
int main(int argc,char** argv){bool ok=argc==2&&gate(argv[1]);OUT("KODI_WIIU_LOCAL_FILE_%s rc=%d (bounded local file)\n",ok?"PASS":"FAIL",ok?0:1);return ok?0:1;}
#endif
