/* Test delle classi originali Kodi estratte senza alterare i metodi. */
#include <coreinit/debug.h>
#include <coreinit/memdefaultheap.h>
#include <coreinit/thread.h>
#include <coreinit/time.h>
#include <whb/proc.h>
#include <array>
#include <atomic>
#include <cstdint>
#include <cerrno>
#include <cstdlib>
#include <deque>
extern "C" {
#include <libavutil/error.h>
}
#include <memory>
#include <thread>
#include "decode_bridge.h"
#include "kodi_original_pool.inc"
#include "fixture_h264.h"

static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
namespace {
constexpr int W=FIXTURE_WIDTH,H=FIXTURE_HEIGHT,DST_Y=W+16,DST_UV=W+12;
constexpr uint8_t PAD=0xa5;
uint32_t crc_plane(const uint8_t *p,int stride,int width,int height,int step)
{
    uint32_t crc=UINT32_C(0xffffffff);
    for(int y=0;y<height;++y) {
        for(int x=0;x<width;++x) {
            crc^=p[x*step];
            for(unsigned bit=0;bit<8;++bit)
                crc=(crc>>1)^((crc&1)?UINT32_C(0xedb88320):0);
        }
        p+=stride;
    }
    return crc^UINT32_C(0xffffffff);
}

bool check_buffer(CVideoBuffer *b,unsigned index,bool hw,uint32_t *actual=nullptr)
{
    if(!b || index>=FIXTURE_FRAMES ||
       b->GetFormat()!=(hw?AV_PIX_FMT_NV12:AV_PIX_FMT_YUV420P))return false;
    YuvImage src{},dst{};
    src.width=dst.width=W;
    src.height=dst.height=H;
    src.cshift_x=dst.cshift_x=1;
    src.cshift_y=dst.cshift_y=1;
    src.bpp=dst.bpp=1;
    b->GetPlanes(src.plane);
    b->GetStrides(src.stride);
    if(!src.plane[0] || !src.plane[1] ||
       src.stride[0]<W || src.stride[1]<(hw?W:W/2) ||
       (!hw && (!src.plane[2] || src.stride[2]<W/2)))return false;
    // Destinazione con stride volutamente diverso, per testare la copia
    // originale Kodi per riga e il padding che il renderer non deve leggere.
    std::array<uint8_t,DST_Y*H> y;
    std::array<uint8_t,DST_UV*H/2> uv,u2;
    y.fill(PAD);uv.fill(PAD);u2.fill(PAD);
    dst.plane[0]=y.data();dst.plane[1]=uv.data();dst.plane[2]=u2.data();
    dst.stride[0]=DST_Y;dst.stride[1]=DST_UV;dst.stride[2]=DST_UV;
    dst.planesize[0]=y.size();dst.planesize[1]=uv.size();dst.planesize[2]=u2.size();
    if(!(hw?CVideoBuffer::CopyNV12Picture(&dst,&src):CVideoBuffer::CopyPicture(&dst,&src)))
        return false;
    uint32_t crc[3]={crc_plane(y.data(),DST_Y,W,H,1),
                     crc_plane(uv.data(),DST_UV,W/2,H/2,hw?2:1),
                     crc_plane(hw?uv.data()+1:u2.data(),DST_UV,W/2,H/2,hw?2:1)};
    for(unsigned i=0;i<3;++i) {
        if(actual)actual[i]=crc[i];
        if(crc[i]!=fixture_crc[index][i])return false;
    }
    for(int row=0;row<H;++row)
        for(int x=W;x<DST_Y;++x)if(y[row*DST_Y+x]!=PAD)return false;
    for(int row=0;row<H/2;++row) {
        for(int x=hw?W:W/2;x<DST_UV;++x)if(uv[row*DST_UV+x]!=PAD)return false;
        for(int x=hw?0:W/2;x<DST_UV;++x)if(u2[row*DST_UV+x]!=PAD)return false;
    }
    return true;
}

struct State {
    bool hw=false;
    std::shared_ptr<CVideoBufferPoolFFmpeg> pool;
    CVideoBuffer *held=nullptr;
    int first_id=-1,other_id=-1;
    unsigned reuse=0,moved=0;
    int64_t held_pts=-1;
};

int sink(void *opaque,AVFrame *frame,unsigned index)
{
    State &s=*static_cast<State*>(opaque);
    if(!frame || !frame->buf[0] || frame->pts!=(int64_t)index*3600 ||
       index!=s.moved || !s.pool)return AVERROR_INVALIDDATA;
    // Kodi GetPictureCommon salva PTS in VideoPicture PRIMA del move_ref.
    // In questo gate isolato verifichiamo il valore sorgente e lo conserviamo
    // separatamente: non pretendiamo di compilare VideoPicture completo.
    int64_t pts=frame->pts;
    OSReport("KODI_BUFFER_TRACE sink_get hw=%u index=%u\n",(unsigned)s.hw,index);
    auto *b=static_cast<CVideoBufferFFmpeg*>(s.pool->Get());
    OSReport("KODI_BUFFER_TRACE sink_get_done hw=%u index=%u\n",(unsigned)s.hw,index);
    if(!b)return AVERROR(ENOMEM);
    const int id=b->GetId();
    if(index && id==s.first_id) {b->Release();return AVERROR_INVALIDDATA;}
    b->SetRef(frame); // esatto metodo originale av_frame_move_ref
    OSReport("KODI_BUFFER_TRACE sink_move_done hw=%u index=%u\n",(unsigned)s.hw,index);
    uint32_t crc[3];
    if(frame->buf[0] || frame->data[0] || frame->opaque_ref ||
       !check_buffer(b,index,s.hw,crc)) {
        b->Release();return AVERROR_INVALIDDATA;
    }
    OSReport("KODI_BUFFER_TRACE sink_copy_done hw=%u index=%u\n",(unsigned)s.hw,index);
    if(!index) {
        s.first_id=id;s.held_pts=pts;
        b->Acquire(); // riferimento del renderer, come CLinuxRendererGL
        s.held=b;
    } else {
        if(s.other_id==id)++s.reuse;
        s.other_id=id;
    }
    // Rilascia riferimento decoder; solo quello renderer del primo resta.
    b->Release();
    OSReport("KODI_BUFFER_TRACE sink_release_done hw=%u index=%u\n",(unsigned)s.hw,index);
    if(!check_buffer(s.held,0,s.hw))return AVERROR_INVALIDDATA;
    ++s.moved;
    OSReport("KODI_WIIU_KODIBUF_FRAME hw=%u index=%u id=%d pts=%lld crc=%08x/%08x/%08x moved=1\n",
        (unsigned)s.hw,index,id,(long long)pts,(unsigned)crc[0],(unsigned)crc[1],(unsigned)crc[2]);
    return 0;
}

// Prova di mutex ricorsivo originale e contesa su vero thread Wii U.
// Nessuno stub di lock, nessuna forzatura dello scheduler.
bool lock_gate()
{
    OSReport("KODI_BUFFER_TRACE lock_gate_enter\n");
    CCriticalSection lock;
    std::atomic<int> stage{0};
    lock.lock();
    bool recursive=lock.try_lock();
    if(!recursive){lock.unlock();return false;}
    std::thread worker([&]{
        if(lock.try_lock()) {
            lock.unlock();
            stage.store(-1);
            return;
        }
        stage.store(1);
        lock.lock();
        stage.store(2);
        lock.unlock();
    });
    for(unsigned n=0;n<3000 && !stage.load();++n)
        OSSleepTicks(OSMicrosecondsToTicks(1000));
    bool blocked=stage.load()==1;
    lock.unlock(); // resta un livello ricorsivo
    OSSleepTicks(OSMicrosecondsToTicks(5000));
    bool nested=stage.load()==1;
    lock.unlock();
    worker.join();
    bool ok=blocked&&nested&&stage.load()==2&&!lock.IsLocked();
    OSReport("KODI_WIIU_KODIBUF_LOCK recursive=%u blocked=%u nested=%u joined=%u\n",
        (unsigned)recursive,(unsigned)blocked,(unsigned)nested,(unsigned)ok);
    return ok;
}
// Solo diagnosi del blocco precedente alla costruzione pool: distingue
// gli allocatori reali e i componenti originali senza sostituire i metodi Kodi.
bool allocation_probe(const char *phase, bool full)
{
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s malloc_enter\n",phase);
    void *raw=std::malloc(64);
    if(!raw)return false;
    auto *bytes=static_cast<volatile unsigned char*>(raw);
    bytes[0]=0x5a;
    bytes[63]=0xa5;
    bool ok=bytes[0]==0x5a&&bytes[63]==0xa5;
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s malloc_done ok=%u\n",phase,(unsigned)ok);
    std::free(raw);
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s free_done\n",phase);
    if(!ok||!full)return ok;

    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s native_heap_enter\n",phase);
    raw=MEMAllocFromDefaultHeapEx(64,16);
    if(!raw)return false;
    bytes=static_cast<volatile unsigned char*>(raw);
    bytes[0]=0x36;bytes[63]=0x63;
    ok=bytes[0]==0x36&&bytes[63]==0x63;
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s native_heap_done ok=%u\n",phase,(unsigned)ok);
    MEMFreeToDefaultHeap(raw);
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s native_free_done\n",phase);
    if(!ok)return false;

    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s mutex_construct\n",phase);
    {
        CCriticalSection mutex;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s mutex_created\n",phase);
        mutex.lock();
        bool again=mutex.try_lock();
        if(again)mutex.unlock();
        mutex.unlock();
        if(!again||mutex.IsLocked())return false;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s mutex_unlock_done\n",phase);
    }
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s mutex_destroyed\n",phase);

    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s deque_construct\n",phase);
    {
        std::deque<int> deque;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s deque_created\n",phase);
        deque.push_back(7);deque.push_back(11);
        if(deque.front()!=7||deque.back()!=11||deque.size()!=2)return false;
        deque.pop_front();deque.pop_back();
        if(!deque.empty())return false;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s deque_use_done\n",phase);
    }
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s deque_destroyed\n",phase);

    // Le operazioni del precedente lock gate erano prevalentemente
    // load/store. Qui eseguiamo veri RMW PPC allineati e controllati.
    alignas(32) std::atomic<int> count{1};
    static_assert(std::atomic<int>::is_always_lock_free,"RMW PPC32 richiesto");
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s atomic_fetch_add\n",phase);
    int prior=count.fetch_add(1,std::memory_order_seq_cst);
    if(prior!=1||count.load()!=2)return false;
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s atomic_add_done\n",phase);
    int expected=2;
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s atomic_cas\n",phase);
    if(!count.compare_exchange_strong(expected,3,std::memory_order_seq_cst)||count.load()!=3)return false;
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s atomic_cas_done\n",phase);
    expected=2;
    if(count.compare_exchange_strong(expected,4,std::memory_order_seq_cst)||expected!=3)return false;
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s atomic_fetch_sub\n",phase);
    if(count.fetch_sub(2,std::memory_order_seq_cst)!=3||count.load()!=1)return false;
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s atomic_sub_done\n",phase);

    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s shared_construct\n",phase);
    {
        auto shared=std::make_shared<int>(42);
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s shared_construct_done\n",phase);
        if(!shared||*shared!=42)return false;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s strong_get_done\n",phase);
        if(shared.use_count()!=1)return false;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s strong_count_done\n",phase);
        {
            OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s strong_copy\n",phase);
            auto copy=shared;
            OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s strong_copy_done\n",phase);
            if(copy.get()!=shared.get()||shared.use_count()!=2)return false;
        }
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s strong_copy_destroyed\n",phase);
        if(shared.use_count()!=1)return false;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s weak_construct\n",phase);
        std::weak_ptr<int> weak=shared;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s weak_construct_done\n",phase);
        if(weak.expired()||weak.use_count()!=1)return false;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s weak_count_done\n",phase);
        {
            OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s weak_lock\n",phase);
            auto held=weak.lock();
            OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s weak_lock_done\n",phase);
            if(!held||*held!=42||held.get()!=shared.get()||held.use_count()!=2)return false;
        }
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s weak_lock_destroyed\n",phase);
        if(shared.use_count()!=1)return false;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s shared_reset\n",phase);
        shared.reset();
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s shared_reset_done\n",phase);
        if(!weak.expired()||weak.use_count()!=0||weak.lock())return false;
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s weak_reset\n",phase);
        weak.reset();
        OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s weak_reset_done\n",phase);
    }
    OSReport("KODI_BUFFER_TRACE alloc_probe phase=%s shared_destroyed\n",phase);
    return true;
}
bool pool_gate(bool hw)
{
    State s;
    s.hw=hw;
    OSReport("KODI_BUFFER_TRACE pool_create hw=%u\n",(unsigned)hw);
    s.pool=std::make_shared<CVideoBufferPoolFFmpeg>();
    OSReport("KODI_BUFFER_TRACE pool_created hw=%u\n",(unsigned)hw);
    std::weak_ptr<IVideoBufferPool> weak=s.pool;
    OSReport("KODI_BUFFER_TRACE bridge_enter hw=%u\n",(unsigned)hw);
    bool ok=KodiDecodeToPool(hw,sink,&s)==0;
    OSReport("KODI_BUFFER_TRACE bridge_done hw=%u ok=%u\n",(unsigned)hw,(unsigned)ok);
    // C bridge ha realmente liberato AVCodecContext, AVFormatContext e AVIO.
    ok=ok&&s.moved==FIXTURE_FRAMES&&s.reuse==FIXTURE_FRAMES-2&&s.held_pts==0&&
       check_buffer(s.held,0,hw);
    if(!ok) {
        if(s.held)s.held->Release();
        return false;
    }
    OSReport("KODI_WIIU_KODIBUF_HELD hw=%u after_decoder_close=1 pts=%lld moved=%u reused=%u\n",
        (unsigned)hw,(long long)s.held_pts,s.moved,s.reuse);
    // Elimina il proprietario del pool: il solo riferimento del renderer
    // deve tenere in vita il pool originale tramite CVideoBuffer::m_pool.
    s.pool.reset();
    bool live=!weak.expired();
    if(!live)return false; // non toccare un puntatore eventualmente distrutto
    std::atomic<bool> workerOk{false};
    OSReport("KODI_BUFFER_TRACE renderer_create hw=%u\n",(unsigned)hw);
    std::thread renderer([&]{
        OSReport("KODI_BUFFER_TRACE renderer_enter hw=%u\n",(unsigned)hw);
        workerOk.store(check_buffer(s.held,0,hw));
        s.held->Release(); // ultimo riferimento, può distruggere il pool
    });
    renderer.join();
    s.held=nullptr; // non dereferenziare dopo ultimo Release
    bool expired=weak.expired();
    ok=live&&expired&&workerOk.load();
    OSReport("KODI_WIIU_KODIBUF_POOL hw=%u weak_alive=%u final_expired=%u worker=%u\n",
        (unsigned)hw,(unsigned)live,(unsigned)expired,(unsigned)workerOk.load());
    return ok;
}
} // namespace

int main()
{
    WHBProcInit();
    bool ok=allocation_probe("before_lock",false);
    if(ok)ok=lock_gate();
    OSReport("KODI_BUFFER_TRACE lock_gate_return ok=%u\n",(unsigned)ok);
    if(ok)ok=allocation_probe("after_join",true);
    if(ok)ok=pool_gate(true);
    if(ok)ok=pool_gate(false);
    OSReport("KODI_WIIU_KODIBUF_%s rc=%d (original Kodi buffer methods, not full player)\n",
        ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
