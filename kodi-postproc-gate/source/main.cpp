/* CDVDVideoPPFFmpeg originale con manager e servizio CPU reali. */
#include "kodi_postproc_original.h"
#include "kodi_clog_original.h"
#include "utils/CPUInfo.h"
#include "ServiceBroker.h"
extern "C" {
#include <libavutil/mem.h>
#include <libpostproc/postprocess.h>
}
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <array>
#include <cstring>
#include <memory>

static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
namespace {
constexpr int W=64,H=48;
const int strides[3]={96,64,64},widths[3]={64,32,32},heights[3]={48,24,24};
constexpr int bytes=96*48+64*48;
uint8_t sample(unsigned p,int x,int y,bool pattern)
{return uint8_t(70+12*p+(pattern?10*((x/8+y/8)%2):0));}
uint32_t crc32_active(const uint8_t* d,int p)
{
    uint32_t crc=0xffffffff;
    for(int y=0;y<heights[p];++y)for(int x=0;x<widths[p];++x) {
        crc^=d[y*strides[p]+x];
        for(unsigned b=0;b<8;++b)crc=(crc>>1)^((crc&1)?0xedb88320:0);
    }
    return ~crc;
}
struct Release {void operator()(CVideoBuffer* b)const{if(b)b->Release();}};
using Lease=std::unique_ptr<CVideoBuffer,Release>;
class InspectPostproc final:public CDVDVideoPPFFmpeg
{
public:
    using CDVDVideoPPFFmpeg::CDVDVideoPPFFmpeg;
    bool initialized()const{return m_pContext&&m_pMode&&m_iInitWidth==W&&m_iInitHeight==H;}
    bool empty()const{return !m_pContext&&!m_pMode&&!m_iInitWidth&&!m_iInitHeight;}
    bool invalidMode()const{return m_pContext&&!m_pMode;}
    const void* context()const{return m_pContext;}
    const void* mode()const{return m_pMode;}
};

void prepare_picture(VideoPicture& p,CVideoBuffer* b,AVPixelFormat format)
{
    p.Reset();
    p.videoBuffer=b;
    p.pts=40000.0;p.dts=0.0;p.iFlags=DVP_FLAG_INTERLACED|DVP_FLAG_TOP_FIELD_FIRST;
    p.iDuration=40000.0;p.iFrameType=FRAME_TYPE_P;
    p.m_originalColorPrimaries=AVCOL_PRI_UNSPECIFIED;
    p.displayMetadata={};p.lightMetadata={};p.pixelFormat=format;
    p.iWidth=W;p.iHeight=H;p.iDisplayWidth=W;p.iDisplayHeight=H;
    p.qstride=4;p.qscale_type=0;p.pict_type=0;
}
bool fill(CVideoBuffer& b,bool pattern)
{
    b.SetDimensions(W,H,strides);
    uint8_t* planes[3]{};
    b.GetPlanes(planes);
    std::memset(b.GetMemPtr(),0xA5,bytes);
    for(int p=0;p<3;++p) {
        if(!planes[p])return false;
        for(int y=0;y<heights[p];++y)for(int x=0;x<widths[p];++x)
            planes[p][y*strides[p]+x]=sample(p,x,y,pattern);
    }
    return true;
}
bool verify_input(CVideoBuffer& b,bool pattern)
{
    uint8_t* planes[3]{};b.GetPlanes(planes);
    for(int p=0;p<3;++p)for(int y=0;y<heights[p];++y)for(int x=0;x<strides[p];++x)
        if(planes[p][y*strides[p]+x]!=(x<widths[p]?sample(p,x,y,pattern):0xA5))return false;
    return true;
}
bool run(CProcessInfo& info,InspectPostproc& pp,const char* label,bool pattern,bool deinterlace,
         const uint32_t expected[3],const unsigned changed[3])
{
    auto& manager=info.GetVideoBufferManager();
    VideoPicture p;
    Lease input(manager.Get(AV_PIX_FMT_YUV420P,bytes,nullptr));
    Lease scratch(manager.Get(AV_PIX_FMT_YUV420P,bytes,nullptr));
    if(!input||!scratch||input.get()==scratch.get()||!fill(*input,pattern))return false;
    scratch->SetDimensions(W,H,strides);
    std::memset(scratch->GetMemPtr(),0xCC,bytes);
    CVideoBuffer* expected_output=scratch.get();scratch.reset();
    // Una referenza esterna verifica l'input anche dopo il vero SetParams/Release.
    input->Acquire();
    prepare_picture(p,input.get(),AV_PIX_FMT_YUV420P);
    p.qp_table=static_cast<int8_t*>(av_malloc(64));
    if(!p.qp_table)return false;
    std::memset(p.qp_table,20,64);
    pp.Process(&p);
    if(p.videoBuffer==input.get()) {
        av_freep(&p.qp_table);return false;
    }
    // Process originale ha consumato/liberato la tabella QP. Non riutilizzare
    // il puntatore (l'originale non lo azzera dopo la copia dei parametri).
    p.qp_table=nullptr;
    unsigned flags=DVP_FLAG_INTERLACED|DVP_FLAG_TOP_FIELD_FIRST;
    if(deinterlace)flags&=~DVP_FLAG_INTERLACED;
    if(!pp.initialized()||p.videoBuffer!=expected_output||p.videoBuffer->GetFormat()!=AV_PIX_FMT_YUV420P||
       p.pts!=40000.0||p.dts!=0.0||p.iDuration!=40000.0||p.iFlags!=flags||p.iFrameType!=FRAME_TYPE_P||
       p.iWidth!=W||p.iHeight!=H||p.iDisplayWidth!=W||p.iDisplayHeight!=H||
       !verify_input(*input,pattern))return false;
    uint8_t* planes[3]{};int actual_strides[3]{};
    p.videoBuffer->GetPlanes(planes);p.videoBuffer->GetStrides(actual_strides);
    for(int i=0;i<3;++i) {
        if(!planes[i]||actual_strides[i]!=strides[i]||crc32_active(planes[i],i)!=expected[i])return false;
        unsigned n=0;
        for(int y=0;y<heights[i];++y)for(int x=0;x<strides[i];++x) {
            uint8_t v=planes[i][y*strides[i]+x];
            if(x<widths[i])n+=(v!=sample(i,x,y,pattern));
            else if(v!=0xCC)return false;
        }
        if(n!=changed[i])return false;
    }
    p.Reset();input.reset();
    if(p.videoBuffer||p.qp_table)return false;
    OSReport("KODI_WIIU_KODI_POSTPROC_%s crc=%08x,%08x,%08x changed=%u,%u,%u input=1 padding=1 metadata=1 output_reused=1 reset=1 flags=%u\n",
        label,expected[0],expected[1],expected[2],changed[0],changed[1],changed[2],flags);
    return true;
}
bool negative(CProcessInfo& info,InspectPostproc& pp,bool bad_mode)
{
    auto& manager=info.GetVideoBufferManager();
    VideoPicture p;AVPixelFormat fmt=bad_mode?AV_PIX_FMT_YUV420P:AV_PIX_FMT_NV12;
    Lease src(manager.Get(fmt,bytes,nullptr));
    if(!src)return false;
    src->SetDimensions(W,H,strides);
    src->Acquire();
    prepare_picture(p,src.get(),fmt);
    p.qp_table=static_cast<int8_t*>(av_malloc(64));
    if(!p.qp_table)return false;
    std::memset(p.qp_table,20,64);
    int8_t* old_qp=p.qp_table;
    pp.Process(&p);
    const bool ok=p.videoBuffer==src.get()&&p.qp_table==old_qp&&p.pts==40000.0&&
        p.iFlags==(DVP_FLAG_INTERLACED|DVP_FLAG_TOP_FIELD_FIRST)&&
        (bad_mode?pp.invalidMode():pp.empty());
    // I due rami negativi originali non consumano la tabella.
    if(ok)av_freep(&p.qp_table);
    else if(p.videoBuffer==src.get())av_freep(&p.qp_table);
    else p.qp_table=nullptr;
    p.Reset();src.reset();
    if(ok)OSReport("KODI_WIIU_KODI_POSTPROC_%s retained=1 qp_unconsumed=1 metadata=1 context=%s\n",
        bad_mode?"INVALID":"UNSUPPORTED",bad_mode?"mode_null":"empty");
    return ok;
}
bool gate()
{
    auto cpu=CCPUInfo::GetCPUInfo();
    if(!cpu||cpu->GetCPUFeatures()!=0)return false;
    CServiceBroker::RegisterCPUInfo(cpu);
    if(CServiceBroker::GetCPUInfo()!=cpu)return false;
    CProcessInfo info;
    InspectPostproc pp(info);
    const uint32_t constant_crc[]={0xbcfbaba1,0xeb060c07,0x91e726b8};
    const uint32_t de_crc[]={0x8c53be50,0x7e5cf4ff,0x429b56ab};
    const uint32_t li_crc[]={0x81d1aa81,0xad07b908,0x60266ecd};
    const unsigned no_changes[]={0,0,0},de_changes[]={3008,704,704},li_changes[]={320,64,64};
    if(!pp.empty())return false;
    pp.SetType("de",false);
    if(!run(info,pp,"CONSTANT",false,false,constant_crc,no_changes))return false;
    const void* ctx=pp.context();const void* mode=pp.mode();
    pp.SetType("de",false);
    if(!run(info,pp,"DEBLOCK",true,false,de_crc,de_changes)||pp.context()!=ctx||pp.mode()!=mode)return false;
    pp.SetType("li",true);
    if(!pp.empty()||!run(info,pp,"LINEAR",true,true,li_crc,li_changes))return false;
    pp.SetType("kodi_no_such_postproc",false);
    if(!pp.empty()||!negative(info,pp,true))return false;
    pp.SetType("de",false);
    if(!pp.empty()||!negative(info,pp,false))return false;
    info.GetVideoBufferManager().ReleasePools();
    if(!pp.empty())return false;
    CServiceBroker::UnregisterCPUInfo();
    cpu.reset();
    if(CServiceBroker::GetCPUInfo())return false;
    OSReport("KODI_WIIU_KODI_POSTPROC_LIFETIME context_reused=1 type_reset=1 invalid_cleanup=1 pools_released=1 cpu_unregistered=1\n");
    return true;
}
}
int main()
{
    WHBProcInit();
    bool ok=!CServiceBroker::IsLoggingUp();
    if(ok)CServiceBroker::CreateLogging();
    if(ok)ok=CServiceBroker::IsLoggingUp()&&gate();
    CServiceBroker::UnregisterCPUInfo();
    if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
    spdlog::shutdown();
    if(ok)ok=!CServiceBroker::IsLoggingUp();
    OSReport("KODI_WIIU_KODI_POSTPROC_%s rc=%d (original CDVDVideoPPFFmpeg, direct gate)\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
