// SPDX-License-Identifier: GPL-2.0-or-later
// Original bounded direct WUT H.264 OS API diagnostic, not physical ASIC proof.
#include <coreinit/cache.h>
#include <coreinit/debug.h>
#include <coreinit/mutex.h>
#include <whb/proc.h>
#include <h264.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <malloc.h>
#include <string.h>
#include "fixture_720.h"
#include "annexb_sps.h"
_Static_assert(sizeof(void*)==4&&__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big endian");
enum { PITCH=1280, STORAGE_HEIGHT=720, FRAME_BYTES=PITCH*STORAGE_HEIGHT*3/2,
       ALIGN=1024, GUARD=1024, AU_BYTES=4096, TICKS=3000,MAX_WORK=32*1024*1024 };
_Static_assert(FIXTURE_WIDTH==1280&&FIXTURE_HEIGHT==720&&FIXTURE_FRAMES==8,"Fixture fixed");
_Static_assert(FRAME_BYTES%ALIGN==0&&AU_BYTES%ALIGN==0&&sizeof(fixture_h264)==26880,"Bounds");
static _Alignas(ALIGN) uint8_t input[FIXTURE_FRAMES][AU_BYTES];
static _Alignas(ALIGN) uint8_t surface_storage[FIXTURE_FRAMES][FRAME_BYTES+2*GUARD];
static uint8_t *surface(unsigned i){return surface_storage[i]+GUARD;}
typedef struct {
 OSMutex lock;unsigned cycle,sent,got;bool accepting,failed;
} ProbeState;
static ProbeState state; // user pointer and buffers remain alive until process exit.
static uint32_t crc_plane(const uint8_t *p,unsigned stride,unsigned w,unsigned h,unsigned step){
 // Same independent CRC32 polynomial; byte loop uses 256-entry table for realistic 720p test.
 uint32_t table[256];for(unsigned i=0;i<256;++i){uint32_t x=i;for(unsigned bit=0;bit<8;++bit)x=(x>>1)^((x&1)?UINT32_C(0xedb88320):0);table[i]=x;}
 uint32_t crc=UINT32_C(0xffffffff);
 for(unsigned row=0;row<h;++row){for(unsigned x=0;x<w;++x)crc=(crc>>8)^table[(crc^p[x*step])&255];p+=stride;}
 return crc^UINT32_C(0xffffffff);
}
static bool guards(const uint8_t* p,size_t size){
 for(size_t i=0;i<size;++i){if(p[i]!=0xa5)return false;}
 return true;
}
static void output_callback(H264DecodeOutput *out){
 ProbeState *s=&state;OSLockMutex(&s->lock);
 if(!s->accepting)goto done;
 if(!out||out->userMemory!=s||!out->decodeResults||out->frameCount<=0||out->frameCount>FIXTURE_FRAMES||
    s->got+(unsigned)out->frameCount>s->sent){s->failed=true;goto done;}
 for(int j=0;j<out->frameCount;++j){
  const unsigned i=s->got;const H264DecodeResult *f=out->decodeResults[j];
  if(!f||f->status!=100||f->timestamp!=(double)(i*TICKS)||f->width!=FIXTURE_WIDTH||f->height!=FIXTURE_HEIGHT||
     f->nextLine!=PITCH||f->cropEnableFlag||f->framebuffer!=surface(i)){
   if(f)OSReport("KODI_H264_720_BAD_FRAME cycle=%u index=%u status=%d width=%d height=%d pitch=%d crop=%u buffer=%u\n",s->cycle,i,f->status,f->width,f->height,f->nextLine,(unsigned)f->cropEnableFlag,(unsigned)(f->framebuffer==surface(i)));
   s->failed=true;break;
  }
  DCInvalidateRange(surface_storage[i],sizeof(surface_storage[i]));
  const uint8_t* y=surface(i),*uv=y+PITCH*STORAGE_HEIGHT;
  uint32_t crc[3]={crc_plane(y,PITCH,FIXTURE_WIDTH,FIXTURE_HEIGHT,1),
   crc_plane(uv,PITCH,FIXTURE_WIDTH/2,FIXTURE_HEIGHT/2,2),crc_plane(uv+1,PITCH,FIXTURE_WIDTH/2,FIXTURE_HEIGHT/2,2)};
  const bool guard_ok=guards(surface_storage[i],GUARD)&&guards(surface(i)+FRAME_BYTES,GUARD);
  OSReport("KODI_H264_720_FRAME cycle=%u index=%u pts=%u pitch=%u crc=%08x/%08x/%08x guards=%u\n",
   s->cycle,i,i*TICKS,PITCH,(unsigned)crc[0],(unsigned)crc[1],(unsigned)crc[2],(unsigned)guard_ok);
  for(unsigned p=0;p<3;++p)if(crc[p]!=fixture_crc[i][p])s->failed=true;
  if(!guard_ok)s->failed=true;
  ++s->got;
 }
done:OSUnlockMutex(&s->lock);
}
static bool check(const char *name,H264Error code){
 if(code==H264_ERROR_OK)return true;
 OSReport("KODI_H264_720_API_FAIL %s rc=%08x\n",name,(unsigned)code);return false;
}
static bool cycle(unsigned cycle,uint32_t req){
 ProbeState *s=&state;bool opened=false,begun=false,closed=false,ok=false;
 const size_t rounded=((size_t)req+ALIGN-1)&~((size_t)ALIGN-1);
 uint8_t *storage=memalign(ALIGN,rounded+2*GUARD);
 if(!storage)return false;
 uint8_t *work=storage+GUARD;
 memset(storage,0xa5,rounded+2*GUARD);memset(work,0,req);
 DCFlushRange(storage,rounded+2*GUARD);
 OSLockMutex(&s->lock);s->cycle=cycle;s->sent=s->got=0;s->failed=false;s->accepting=false;OSUnlockMutex(&s->lock);
 void *user=s;
 if(!check("CheckMem",H264DECCheckMemSegmentation(work,req))||
    !check("Init",H264DECInitParam((int32_t)req,work))||!check("Open",H264DECOpen(work)))goto done;
 opened=true;
 if(!check("Callback",H264DECSetParam_FPTR_OUTPUT(work,output_callback))||
    !check("UserMemory",H264DECSetParam_USER_MEMORY(work,&user))||
    !check("OutputMode",H264DECSetParam_OUTPUT_PER_FRAME(work,cycle==0?1:0))||
    !check("Begin",H264DECBegin(work)))goto done;
 begun=true;OSLockMutex(&s->lock);s->accepting=true;OSUnlockMutex(&s->lock);
 for(unsigned i=0;i<FIXTURE_FRAMES;++i){
  size_t len=au_offset[i+1]-au_offset[i];
  if(!len||len>AU_BYTES){OSLockMutex(&s->lock);s->failed=true;OSUnlockMutex(&s->lock);break;}
  memset(input[i],0,AU_BYTES);memcpy(input[i],fixture_h264+au_offset[i],len);
  memset(surface_storage[i],0xa5,sizeof(surface_storage[i]));
  DCFlushRange(input[i],AU_BYTES);DCFlushRange(surface_storage[i],sizeof(surface_storage[i]));
  if(!check("SurfaceMem",H264DECCheckMemSegmentation(surface(i),FRAME_BYTES))||
     !check("Bitstream",H264DECSetBitstream(work,input[i],(uint32_t)len,(double)(i*TICKS)))){
   OSLockMutex(&s->lock);s->failed=true;OSUnlockMutex(&s->lock);break;
  }
  OSLockMutex(&s->lock);++s->sent;OSUnlockMutex(&s->lock);
  H264Error e=H264DECExecute(work,surface(i));
  if(e!=H264_ERROR_OK&&(unsigned)e!=0xe4){check("Execute",e);OSLockMutex(&s->lock);s->failed=true;OSUnlockMutex(&s->lock);break;}
  OSLockMutex(&s->lock);const bool failed=s->failed;OSUnlockMutex(&s->lock);if(failed)break;
 }
 OSLockMutex(&s->lock);unsigned before=s->got;OSUnlockMutex(&s->lock);
 const bool ended=check("End",H264DECEnd(work));if(ended)begun=false;
 OSLockMutex(&s->lock);
 ok=ended&&!s->failed&&s->sent==FIXTURE_FRAMES&&s->got==FIXTURE_FRAMES&&(cycle==0?before==FIXTURE_FRAMES:before<FIXTURE_FRAMES);
 OSReport("KODI_H264_720_DRAIN cycle=%u sent=%u before_end=%u after_end=%u ok=%u\n",cycle,s->sent,before,s->got,(unsigned)ok);
 OSUnlockMutex(&s->lock);
done:
 if(begun&&!check("EndCleanup",H264DECEnd(work)))ok=false;
 OSLockMutex(&s->lock);s->accepting=false;OSUnlockMutex(&s->lock);
 if(opened){closed=check("Close",H264DECClose(work));if(!closed)ok=false;}
 if(!opened||closed){
  DCInvalidateRange(storage,rounded+2*GUARD);
  const bool work_guards=guards(storage,GUARD)&&guards(work+req,rounded-req+GUARD);
  if(!work_guards)ok=false;
  free(storage);
  OSReport("KODI_H264_720_CLOSE cycle=%u closed=%u work_guards=%u ok=%u\n",cycle,(unsigned)closed,(unsigned)work_guards,(unsigned)ok);
 }else{
  // Fail closed; do not free potentially owned memory or start another session.
  OSReport("KODI_H264_720_CLOSE cycle=%u closed=0 work_guards=0 ok=0\n",cycle);
 }
 return ok;
}
int main(void){
 WHBProcInit();OSInitMutex(&state.lock);
 uint32_t req=0;int32_t w=0,h=0;size_t off=0,len=0;
 bool ok=AnnexBFindSps(fixture_h264,au_offset[1],&off,&len);
 if(ok){
  OSReport("KODI_H264_720_SPS offset=%u length=%u\n",(unsigned)off,(unsigned)len);
  ok=check("GetImageSize",H264DECGetImageSize(fixture_h264+off,(int32_t)len,0,&w,&h));
 }
 ok=ok&&w==FIXTURE_WIDTH&&h==FIXTURE_HEIGHT&&check("MemoryRequirement",H264DECMemoryRequirement(66,31,FIXTURE_WIDTH,STORAGE_HEIGHT,&req))&&req>0&&req<=MAX_WORK;
 OSReport("KODI_H264_720_ABI width=%d height=%d pitch=%u work=%u align=1024 profile=66 level=31 fps=30\n",w,h,PITCH,(unsigned)req);
 if(ok)ok=cycle(0,req);
 if(ok)ok=cycle(1,req);
 OSReport("KODI_H264_720_%s rc=%d (OS API only, not ASIC or throughput proof)\n",ok?"PASS":"FAIL",ok?0:1);
 WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();return ok?0:1;
}
