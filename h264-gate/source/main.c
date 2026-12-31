#include <coreinit/cache.h>
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <h264.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <malloc.h>
#include <string.h>
#include "fixture_h264.h"
#include "annexb_sps.h"

_Static_assert(sizeof(void*)==4,"ABI Wii U PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U richiede PowerPC big endian"
#endif
// Ogni access unit e ogni superficie restano vivi fino a End/Close.
// Geometria 96x48 della fixture; maxHeight64 richiesto per work buffer.
// Il test verifica ABI/HLE, non accelerazione fisica o throughput.
enum { PITCH=256, MAX_HEIGHT=64, FRAME_BYTES=PITCH*MAX_HEIGHT*3/2,
       GUARD_BYTES=256, AU_BYTES=1792, TICKS=3600 };
static const size_t au_offset[]={0,419,1332,2408,3676,4977,6383,7916,9590};
_Static_assert(sizeof(fixture_h264)==9590,"fixture differente");
static _Alignas(256) uint8_t input[FIXTURE_FRAMES][AU_BYTES];
static _Alignas(256) uint8_t surfaces[FIXTURE_FRAMES][FRAME_BYTES+GUARD_BYTES];

typedef struct {
    unsigned cycle, sent, got;
    bool failed;
} ProbeState;
static ProbeState *active;

static uint32_t crc_plane(const uint8_t *p, unsigned stride, unsigned w,
                          unsigned h, unsigned step)
{
    uint32_t crc=UINT32_C(0xffffffff);
    for (unsigned y=0;y<h;++y) {
        for (unsigned x=0;x<w;++x) {
            crc ^= p[x*step];
            for (unsigned bit=0;bit<8;++bit)
                crc=(crc>>1)^((crc&1)?UINT32_C(0xedb88320):0);
        }
        p+=stride;
    }
    return crc^UINT32_C(0xffffffff);
}

static void output_callback(H264DecodeOutput *out)
{
    ProbeState *s=active;
    if (!s) return;
    if (!out || out->userMemory != s || !out->decodeResults ||
        out->frameCount<=0 || out->frameCount>FIXTURE_FRAMES ||
        s->got+(unsigned)out->frameCount>s->sent) {
        s->failed=true;
        return;
    }
    for (int j=0;j<out->frameCount;++j) {
        unsigned i=s->got;
        const H264DecodeResult *f=out->decodeResults[j];
        if (!f || f->status!=100 || f->timestamp!=(double)(i*TICKS) ||
            f->width!=FIXTURE_WIDTH || f->height!=FIXTURE_HEIGHT ||
            f->nextLine!=PITCH || f->cropEnableFlag ||
            f->framebuffer!=surfaces[i]) {
            if (f) OSReport("KODI_WIIU_H264_BAD_FRAME cycle=%u index=%u status=%d width=%d height=%d pitch=%d crop=%u buffer_match=%u\n",
                s->cycle,i,f->status,f->width,f->height,f->nextLine,
                (unsigned)f->cropEnableFlag,(unsigned)(f->framebuffer==surfaces[i]));
            s->failed=true;
            return;
        }
        // Il backend consegna NV12; leggere soltanto pixel visibili.
        DCInvalidateRange(surfaces[i],FRAME_BYTES+GUARD_BYTES);
        const uint8_t *y=surfaces[i], *uv=y+PITCH*FIXTURE_HEIGHT;
        uint32_t crc[3]={crc_plane(y,PITCH,FIXTURE_WIDTH,FIXTURE_HEIGHT,1),
                         crc_plane(uv,PITCH,FIXTURE_WIDTH/2,FIXTURE_HEIGHT/2,2),
                         crc_plane(uv+1,PITCH,FIXTURE_WIDTH/2,FIXTURE_HEIGHT/2,2)};
        OSReport("KODI_WIIU_H264_FRAME cycle=%u index=%u pts=%u pitch=%u crc=%08x/%08x/%08x\n",
            s->cycle,i,i*TICKS,PITCH,(unsigned)crc[0],(unsigned)crc[1],(unsigned)crc[2]);
        for(unsigned p=0;p<3;++p)
            if(crc[p]!=fixture_crc[i][p]) s->failed=true;
        for(unsigned k=FRAME_BYTES;k<FRAME_BYTES+GUARD_BYTES;++k)
            if(surfaces[i][k]!=0xa5) s->failed=true;
        ++s->got;
    }
}

static bool check(const char *name,H264Error code)
{
    if(code==H264_ERROR_OK) return true;
    OSReport("KODI_WIIU_H264_API_FAIL %s rc=%08x\n",name,(unsigned)code);
    return false;
}
static bool decode_cycle(unsigned cycle, uint32_t work_size)
{
    ProbeState s={.cycle=cycle};
    bool opened=false,begun=false,closed=false,ok=false;
    void *work=memalign(256,work_size);
    if(!work) return false;
    memset(work,0,work_size);
    active=&s;
    void *user=&s;
    if(!check("Init",H264DECInitParam((int32_t)work_size,work)) ||
       !check("Open",H264DECOpen(work))) goto done;
    opened=true;
    if(!check("Callback",H264DECSetParam_FPTR_OUTPUT(work,output_callback)) ||
       !check("UserMemory",H264DECSetParam_USER_MEMORY(work,&user)) ||
       !check("OutputMode",H264DECSetParam_OUTPUT_PER_FRAME(work,cycle==0?1:0)) ||
       !check("Begin",H264DECBegin(work))) goto done;
    begun=true;
    for(unsigned i=0;i<FIXTURE_FRAMES;++i) {
        const size_t len=au_offset[i+1]-au_offset[i];
        if(len==0 || len>AU_BYTES){s.failed=true;break;}
        memset(input[i],0,AU_BYTES);
        memcpy(input[i],fixture_h264+au_offset[i],len);
        memset(surfaces[i],0xa5,FRAME_BYTES+GUARD_BYTES);
        DCFlushRange(input[i],AU_BYTES);
        DCFlushRange(surfaces[i],FRAME_BYTES+GUARD_BYTES);
        if(!check("Bitstream",H264DECSetBitstream(work,input[i],(uint32_t)len,(double)(i*TICKS)))) {
            s.failed=true;break;
        }
        ++s.sent; // callback può avvenire dentro Execute.
        H264Error e=H264DECExecute(work,surfaces[i]);
        if(e!=H264_ERROR_OK && (unsigned)e!=0xe4) {
            check("Execute",e);s.failed=true;break;
        }
        if(s.failed) break;
    }
    unsigned before=s.got;
    if(!check("End",H264DECEnd(work))) s.failed=true;
    begun=false;
    // Modalità 0 deve effettivamente drenare almeno un frame dopo Execute.
    // Cemu 2.6 bufferizza 5; non affermiamo questo numero come ABI hardware.
    ok=!s.failed && s.sent==FIXTURE_FRAMES && s.got==FIXTURE_FRAMES &&
       (cycle==0 ? before==FIXTURE_FRAMES : before<FIXTURE_FRAMES);
    OSReport("KODI_WIIU_H264_DRAIN cycle=%u sent=%u before_end=%u after_end=%u ok=%u\n",
        cycle,s.sent,before,s.got,(unsigned)ok);
done:
    if(begun && !check("EndCleanup",H264DECEnd(work))) ok=false;
    if(opened) {
        closed=check("Close",H264DECClose(work));
        if(!closed) ok=false;
    }
    active=NULL;
    // Se Close fallisce, non liberare memoria ancora eventualmente posseduta
    // dal decoder: il gate termina con errore, senza recupero fittizio.
    if(!opened || closed) free(work);
    OSReport("KODI_WIIU_H264_CLOSE cycle=%u ok=%u\n",cycle,(unsigned)ok);
    return ok;
}
int main(void)
{
    WHBProcInit();
    uint32_t req=0;
    int32_t w=0,h=0;
    size_t sps_offset=0,sps_len=0;
    bool ok=AnnexBFindSps(fixture_h264,au_offset[1],&sps_offset,&sps_len);
    if(ok) {
        OSReport("KODI_WIIU_H264_SPS offset=%u length=%u\n",
            (unsigned)sps_offset,(unsigned)sps_len);
        // Il parser HLE di Cemu richiede che gli RBSP trailing bits
        // coincidano con la fine del buffer: passare il solo NAL SPS.
        ok=check("GetImageSize",H264DECGetImageSize(fixture_h264+sps_offset,
            (int32_t)sps_len,0,&w,&h));
    }
    ok=ok && w==FIXTURE_WIDTH && h==FIXTURE_HEIGHT;
    ok=ok && check("MemoryRequirement",H264DECMemoryRequirement(66,10,
        FIXTURE_WIDTH,MAX_HEIGHT,&req));
    ok=ok && req>0 && req<=16*1024*1024;
    OSReport("KODI_WIIU_H264_ABI ppc32 big_endian width=%d height=%d work=%u\n",
        w,h,(unsigned)req);
    if(ok) ok=decode_cycle(0,req);
    if(ok) ok=decode_cycle(1,req);
    OSReport("KODI_WIIU_H264_%s rc=%d (OS API only, not ASIC proof)\n",
        ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();
    (void)WHBProcIsRunning();
    WHBProcShutdown();
    return ok?0:1;
}
