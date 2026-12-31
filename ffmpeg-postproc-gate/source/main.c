/* FFmpeg 6.0.1 libpostproc GPL: dati sintetici, oracolo pixel indipendente. */
#include <libpostproc/postprocess.h>
#include <libavutil/avutil.h>
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

_Static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
enum { W=64,H=48,HEAD=32,TAIL=256 };
static const int stride[3]={96,64,64}, width[3]={64,32,32},height[3]={48,24,24};
static uint8_t sample(unsigned p,int x,int y,bool pattern)
{
    return (uint8_t)(70+12*p+(pattern?10*((x/8+y/8)%2):0));
}
static uint32_t crc32_active(const uint8_t* d,int p)
{
    uint32_t crc=0xffffffff;
    for(int y=0;y<height[p];++y)for(int x=0;x<width[p];++x) {
        crc^=d[y*stride[p]+x];
        for(unsigned b=0;b<8;++b)crc=(crc>>1)^((crc&1)?0xedb88320:0);
    }
    return ~crc;
}
static bool guards(const uint8_t* data,int p,uint8_t expected)
{
    for(int x=0;x<HEAD;++x)if(data[x]!=expected)return false;
    const uint8_t* a=data+HEAD;
    for(int y=0;y<height[p];++y)for(int x=width[p];x<stride[p];++x)
        if(a[y*stride[p]+x]!=expected)return false;
    for(int x=0;x<TAIL;++x)if(a[stride[p]*height[p]+x]!=expected)return false;
    return true;
}
static bool run(const char* label,const char* type,bool pattern,const uint32_t expected_crc[3],
                const unsigned expected_changed[3])
{
    bool ok=true;
    uint8_t *inmem[3]={0},*outmem[3]={0},*dst[3]={0};
    const uint8_t* src[3]={0};
    pp_context* ctx=pp_get_context(W,H,PP_FORMAT_420);
    pp_mode* mode=pp_get_mode_by_name_and_quality(type,PP_QUALITY_MAX);
    if(!ctx||!mode)ok=false;
    for(int p=0;ok&&p<3;++p) {
        const size_t n=HEAD+stride[p]*height[p]+TAIL;
        inmem[p]=malloc(n);outmem[p]=malloc(n);
        if(!inmem[p]||!outmem[p]){ok=false;break;}
        memset(inmem[p],0xA5,n);memset(outmem[p],0xCC,n);
        uint8_t* d=inmem[p]+HEAD;
        src[p]=d;dst[p]=outmem[p]+HEAD;
        for(int y=0;y<height[p];++y)for(int x=0;x<width[p];++x)d[y*stride[p]+x]=sample(p,x,y,pattern);
    }
    int8_t qp[64];
    memset(qp,20,sizeof(qp));
    uint32_t crc[3]={0};unsigned changes[3]={0};
    if(ok) {
        pp_postprocess(src,stride,dst,stride,W,H,qp,4,mode,ctx,0);
        for(int p=0;ok&&p<3;++p) {
            if(!guards(inmem[p],p,0xA5)||!guards(outmem[p],p,0xCC)){ok=false;break;}
            for(int y=0;y<height[p];++y)for(int x=0;x<width[p];++x) {
                uint8_t v=sample(p,x,y,pattern),after=dst[p][y*stride[p]+x];
                if(src[p][y*stride[p]+x]!=v||after<70+12*p||after>70+12*p+(pattern?10:0))ok=false;
                changes[p]+=(after!=v);
            }
            crc[p]=crc32_active(dst[p],p);
            if(crc[p]!=expected_crc[p]||changes[p]!=expected_changed[p])ok=false;
        }
    }
    if(mode)pp_free_mode(mode);
    if(ctx)pp_free_context(ctx);
    for(int p=0;p<3;++p){free(inmem[p]);free(outmem[p]);}
    OSReport("KODI_WIIU_POSTPROC_%s crc=%08x,%08x,%08x changed=%u,%u,%u guards=%d freed=1\n",
        label,crc[0],crc[1],crc[2],changes[0],changes[1],changes[2],ok?1:0);
    return ok;
}
int main(void)
{
    WHBProcInit();
    unsigned version=postproc_version();
    bool ok=version==LIBPOSTPROC_VERSION_INT&&version==((57<<16)|(1<<8)|100)&&
        strstr(postproc_license(),"GPL")&&strstr(postproc_configuration(),"--enable-gpl")&&
        strstr(postproc_configuration(),"--disable-network");
    if(ok)OSReport("KODI_WIIU_POSTPROC_ABI version=57.1.100 gpl=1 network_disabled=1\n");
    const uint32_t constant_crc[]={0xbcfbaba1,0xeb060c07,0x91e726b8};
    const uint32_t block_crc[]={0x8c53be50,0x7e5cf4ff,0x429b56ab};
    const uint32_t linear_crc[]={0x81d1aa81,0xad07b908,0x60266ecd};
    const unsigned no_changes[]={0,0,0},de_changes[]={3008,704,704},li_changes[]={320,64,64};
    if(ok)ok=run("CONSTANT","de",false,constant_crc,no_changes);
    if(ok)ok=run("DEBLOCK","de",true,block_crc,de_changes);
    if(ok)ok=run("LINEAR","li",true,linear_crc,li_changes);
    if(ok) {
        pp_mode* invalid=pp_get_mode_by_name_and_quality("kodi_no_such_postproc",PP_QUALITY_MAX);
        ok=invalid==NULL;
        pp_free_mode(invalid);
        if(ok)OSReport("KODI_WIIU_POSTPROC_NEGATIVE unknown_mode_rejected=1\n");
    }
    OSReport("KODI_WIIU_POSTPROC_%s rc=%d (isolated GPL libpostproc)\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
