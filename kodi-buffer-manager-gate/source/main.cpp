/* Prova originale gestione pool e memoria video, nessun codec fittizio. */
#include "cores/VideoPlayer/Buffers/VideoBuffer.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <array>
#include <cstring>
#include <memory>
#include <vector>

static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
namespace {
struct ReturnBuffer { void operator()(CVideoBuffer* b)const {if(b)b->Release();} };
using Lease=std::unique_ptr<CVideoBuffer,ReturnBuffer>;
constexpr int W=32,H=24;
uint8_t sample(unsigned p,unsigned x,unsigned y)
{return uint8_t(19+53*p+7*x+11*y);}
bool layout(CVideoBuffer& b,AVPixelFormat format,int width,int height,
            const int (&strides)[3],const int (&offsets)[3])
{
    if(b.GetFormat()!=format||!b.GetMemPtr())return false;
    b.SetDimensions(width,height,strides);
    uint8_t* planes[3]{};
    int actual[3]{};
    b.GetPlanes(planes);b.GetStrides(actual);
    for(unsigned i=0;i<3;++i)
        if(planes[i]!=b.GetMemPtr()+offsets[i]||actual[i]!=strides[i])return false;
    return true;
}
bool copy_planar(CVideoBuffer& b,const int (&strides)[3],const int (&offsets)[3],int size,unsigned bpp)
{
    std::memset(b.GetMemPtr(),0xA5,size);
    YuvImage dst{},src{};
    b.GetPlanes(dst.plane);b.GetStrides(dst.stride);
    dst.width=src.width=W;dst.height=src.height=H;
    dst.bpp=src.bpp=bpp;dst.cshift_x=src.cshift_x=dst.cshift_y=src.cshift_y=1;
    std::array<std::vector<uint8_t>,3> input;
    for(unsigned p=0;p<3;++p) {
        const int row=(p?W/2:W)*int(bpp),rows=p?H/2:H;
        src.stride[p]=row+3;
        input[p].assign(src.stride[p]*rows,0xCC);
        for(int y=0;y<rows;++y)for(int x=0;x<row;++x)input[p][y*src.stride[p]+x]=sample(p,x,y);
        src.plane[p]=input[p].data();
    }
    if(!CVideoBuffer::CopyPicture(&dst,&src))return false;
    for(unsigned p=0;p<3;++p) {
        const int row=(p?W/2:W)*int(bpp),rows=p?H/2:H;
        for(int y=0;y<rows;++y)for(int x=0;x<strides[p];++x)
            if(b.GetMemPtr()[offsets[p]+y*strides[p]+x]!=(x<row?sample(p,x,y):0xA5))return false;
    }
    return true;
}
bool copy_nv12(CVideoBuffer& b,const int (&strides)[3],const int (&offsets)[3],int size)
{
    std::memset(b.GetMemPtr(),0xA5,size);
    YuvImage dst{},src{};b.GetPlanes(dst.plane);b.GetStrides(dst.stride);
    dst.width=src.width=W;dst.height=src.height=H;
    std::array<std::vector<uint8_t>,2> input;
    for(unsigned p=0;p<2;++p) {
        const int rows=p?H/2:H;
        src.stride[p]=W+5;input[p].assign(src.stride[p]*rows,0xCC);
        for(int y=0;y<rows;++y)for(int x=0;x<W;++x)input[p][y*src.stride[p]+x]=sample(p,x,y);
        src.plane[p]=input[p].data();
    }
    if(!CVideoBuffer::CopyNV12Picture(&dst,&src))return false;
    for(unsigned p=0;p<2;++p)
        for(int y=0;y<(p?H/2:H);++y)for(int x=0;x<strides[p];++x)
            if(b.GetMemPtr()[offsets[p]+y*strides[p]+x]!=(x<W?sample(p,x,y):0xA5))return false;
    return true;
}
bool sysmem_gate()
{
    CVideoBufferManager m;
    const int stride[3]={40,20,20};
    const int offsets[3]={0,40*24,40*24+20*12};
    const int bytes=40*24+2*20*12;
    IVideoBufferPool* pool=nullptr;
    Lease first(m.Get(AV_PIX_FMT_YUV420P,bytes,&pool));
    if(!first||!pool||dynamic_cast<CVideoBufferSysMem*>(first.get())==nullptr||
       !pool->IsConfigured()||!pool->IsCompatible(AV_PIX_FMT_YUV420P,bytes)||
       pool->IsCompatible(AV_PIX_FMT_YUV420P,bytes+1)||pool->IsCompatible(AV_PIX_FMT_NV12,bytes)||
       !layout(*first,AV_PIX_FMT_YUV420P,W,H,stride,offsets)||!copy_planar(*first,stride,offsets,bytes,1))return false;
    OSReport("KODI_WIIU_BUFFER_MANAGER_I420 layout=1 pixels=1 padding=1 compat=1 bytes=%d\n",bytes);
    first->SetPixelFormat(AV_PIX_FMT_NONE);
    if(first->GetFormat()!=AV_PIX_FMT_YUV420P)return false;
    OSReport("KODI_WIIU_BUFFER_MANAGER_BAD_FORMAT retained=1\n");
    const int first_id=first->GetId();
    auto* first_address=first.get();
    first->Acquire();
    Lease retained(first.get());
    first.reset();
    IVideoBufferPool* reused_pool=nullptr;
    Lease second(m.Get(AV_PIX_FMT_YUV420P,bytes,&reused_pool));
    if(!second||second.get()==first_address||second->GetId()==first_id||
       reused_pool||retained->GetMemPtr()[offsets[1]]!=sample(1,0,0))return false;
    retained.reset();
    Lease third(m.Get(AV_PIX_FMT_YUV420P,bytes,&reused_pool));
    if(!third||third.get()!=first_address||third->GetId()!=first_id||reused_pool)return false;
    OSReport("KODI_WIIU_BUFFER_MANAGER_REUSE retained=1 no_alias=1 same_id=1 pool_out_unchanged=1\n");
    std::weak_ptr<IVideoBufferPool> weak=pool->GetPtr();
    m.ReleasePool(pool);
    if(weak.expired())return false;
    second.reset();
    if(weak.expired())return false;
    third.reset();
    if(!weak.expired())return false;
    IVideoBufferPool* fresh_pool=nullptr;
    Lease fresh(m.Get(AV_PIX_FMT_YUV420P,bytes,&fresh_pool));
    if(!fresh||!fresh_pool||!layout(*fresh,AV_PIX_FMT_YUV420P,W,H,stride,offsets))return false;
    std::weak_ptr<IVideoBufferPool> fresh_weak=fresh_pool->GetPtr();
    fresh.reset();m.ReleasePools();
    if(!fresh_weak.expired())return false;
    OSReport("KODI_WIIU_BUFFER_MANAGER_DISCARD deferred=1 last_return=1 recreate=1 immediate_empty=1\n");
    return true;
}
bool formats_gate()
{
    CVideoBufferManager m;
    const int stride10[3]={72,40,40},off10[3]={0,72*24,72*24+40*12};
    const int bytes10=72*24+2*40*12;
    IVideoBufferPool* p10=nullptr;
    Lease ten(m.Get(AV_PIX_FMT_YUV420P10,bytes10,&p10));
    if(!ten||!p10||!layout(*ten,AV_PIX_FMT_YUV420P10,W,H,stride10,off10)||
       !copy_planar(*ten,stride10,off10,bytes10,2))return false;
    const int shifted[3]={16,off10[1],off10[2]};
    ten->SetDimensions(W,H,stride10,shifted);
    uint8_t* planes[3]{};ten->GetPlanes(planes);
    for(unsigned i=0;i<3;++i)if(planes[i]!=ten->GetMemPtr()+shifted[i])return false;
    OSReport("KODI_WIIU_BUFFER_MANAGER_YUV10 layout=1 byte_copy=1 padding=1 offsets=1 bytes=%d\n",bytes10);
    const int stride_nv[3]={40,40,0},off_nv[3]={0,40*24,40*24+40*12};
    const int bytes_nv=40*24+40*12;
    IVideoBufferPool* pnv=nullptr;
    Lease nv(m.Get(AV_PIX_FMT_NV12,bytes_nv,&pnv));
    if(!nv||!pnv||pnv==p10||!layout(*nv,AV_PIX_FMT_NV12,W,H,stride_nv,off_nv)||
       !copy_nv12(*nv,stride_nv,off_nv,bytes_nv))return false;
    OSReport("KODI_WIIU_BUFFER_MANAGER_NV12 layout=1 pixels=1 padding=1 separate=1 bytes=%d\n",bytes_nv);
    auto preferred=std::make_shared<CVideoBufferPoolSysMem>();
    preferred->Configure(AV_PIX_FMT_NV12,bytes_nv);
    std::weak_ptr<IVideoBufferPool> wp=preferred;
    m.RegisterPool(preferred);
    IVideoBufferPool* reused_pool=nullptr;
    Lease pr(m.Get(AV_PIX_FMT_NV12,bytes_nv,&reused_pool));
    if(!pr||pr.get()==nv.get()||pr->GetId()!=0||reused_pool||
       !layout(*pr,AV_PIX_FMT_NV12,W,H,stride_nv,off_nv))return false;
    preferred.reset();
    std::weak_ptr<IVideoBufferPool> w10=p10->GetPtr(),wnv=pnv->GetPtr();
    ten.reset();
    m.ReleasePools();
    if(!w10.expired()||wnv.expired()||wp.expired())return false;
    pr.reset();if(!wp.expired()||wnv.expired())return false;
    nv.reset();if(!wnv.expired())return false;
    OSReport("KODI_WIIU_BUFFER_MANAGER_REGISTER preferred=1 release_all=1 empty_expired=1 held_expired=1\n");
    return true;
}
}
int main()
{
    WHBProcInit();
    bool ok=!CServiceBroker::IsLoggingUp();
    if(ok)CServiceBroker::CreateLogging();
    if(ok)ok=CServiceBroker::IsLoggingUp()&&sysmem_gate();
    if(ok)ok=formats_gate();
    if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
    spdlog::shutdown();
    if(ok)ok=!CServiceBroker::IsLoggingUp();
    OSReport("KODI_WIIU_BUFFER_MANAGER_%s rc=%d (original SysMem/Pool/Manager)\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
