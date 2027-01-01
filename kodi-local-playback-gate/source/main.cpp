// SPDX-License-Identifier: GPL-2.0-or-later
#include "local_playback.h"
#include "fixture_h264.h"
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <cmath>
#include <cstdint>
#include <cerrno>
#include <libavutil/pixfmt.h>
#include <libavutil/error.h>
namespace {
using namespace kodi_local_playback;
struct Control {unsigned callbacks=0;unsigned stop_at=99;bool ok=true;};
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
 auto& c=*static_cast<Control*>(opaque);
 const unsigned index=c.callbacks++;
 if(index!=f.index||index>=FIXTURE_FRAMES||f.width!=96||f.height!=48||f.format!=PixelFormat::YUV420P||f.pts_us!=int64_t(index)*40000||f.duration_us!=40000||
    !f.plane[0]||!f.plane[1]||!f.plane[2]||f.stride[0]<96||f.stride[1]<48||f.stride[2]<48){c.ok=false;return PresentDecision::Failed;}
 if(f.source_color_space!=AVCOL_SPC_BT470BG||f.full_range){c.ok=false;return PresentDecision::Failed;}
 for(unsigned i=0;i<3;++i)if(f.crc[i]!=fixture_crc[index][i]){c.ok=false;return PresentDecision::Failed;}
 for(int y=0;y<f.height;++y)for(int x=0;x<f.width;++x)if(!color(f,x,y)){c.ok=false;return PresentDecision::Failed;}
 if(index==c.stop_at)return PresentDecision::Stop;
 if(c.stop_at==99)OSReport("KODI_WIIU_LOCAL_PLAYBACK_FRAME index=%u pts_us=%lld crc=%08x/%08x/%08x matrix_bt601=1 pixels=4608\n",index,(long long)f.pts_us,(unsigned)f.crc[0],(unsigned)f.crc[1],(unsigned)f.crc[2]);
 return PresentDecision::Continue;
}
bool complete(const PlaybackResult& r,PlaybackStatus status,unsigned presented){
 return r.status==status&&r.decoded==8&&r.presented==presented&&r.reused==6&&r.held_after_decoder_close&&r.pool_released&&r.ffmpeg_rc==0;
}
bool gate(){
 Control c;auto result=PlayFixture(present,&c);
 if(!c.ok||c.callbacks!=8||!complete(result,PlaybackStatus::Complete,8))return false;
 OSReport("KODI_WIIU_LOCAL_PLAYBACK_COMPLETE decoded=8 callback_presented=8 original_buffer_reuse=6 held_after_close=1 pool_released=1\n");
 Control stop;stop.stop_at=3;result=PlayFixture(present,&stop);
 if(!stop.ok||stop.callbacks!=4||!complete(result,PlaybackStatus::Stopped,3))return false;
 OSReport("KODI_WIIU_LOCAL_PLAYBACK_STOP decoded=8 callback_presented=3 no_further_callback=1 drained=1 pool_released=1\n");
 result=PlayFixture(nullptr,nullptr);if(result.status!=PlaybackStatus::Error||result.decoded||result.presented||result.ffmpeg_rc!=AVERROR(EINVAL))return false;
 OSReport("KODI_WIIU_LOCAL_PLAYBACK_INVALID null_presenter_rejected=1 no_decode=1\n");
 return true;
}
}
int main(){WHBProcInit();bool ok=gate();OSReport("KODI_WIIU_LOCAL_PLAYBACK_%s rc=%d (bounded software local fixture)\n",ok?"PASS":"FAIL",ok?0:1);WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();return ok?0:1;}
