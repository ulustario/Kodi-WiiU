// SPDX-License-Identifier: GPL-2.0-or-later
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <cstddef>
#include <cstdint>
#include <limits>
namespace {
struct alignas(8) PacketWords {
 std::uint32_t pad[2]{};
 std::int64_t pts=25200,dts=25200;
 std::uint32_t data=1;
 std::int32_t size=1641,stream=0;
 std::uint32_t pad2[3]{};
 std::int64_t duration=3600;
};
static_assert(offsetof(PacketWords,pts)==8&&offsetof(PacketWords,dts)==16&&offsetof(PacketWords,data)==24&&offsetof(PacketWords,size)==28&&offsetof(PacketWords,stream)==32&&offsetof(PacketWords,duration)==48);
extern "C" unsigned KodiPacketPredicateExact(const volatile PacketWords*,unsigned);
extern "C" unsigned KodiDurationPredicateExact(std::uint32_t,std::uint32_t);
extern "C" unsigned KodiDurationPredicateWithCR(std::uint32_t,std::uint32_t,std::uint32_t*);
extern "C" unsigned KodiDurationPredicateUncertain(std::uint32_t,std::uint32_t);
extern "C" unsigned KodiDurationPredicateUncertainWithCR(std::uint32_t,std::uint32_t,std::uint32_t*);
constexpr std::int64_t NOPTS=std::numeric_limits<std::int64_t>::min();
constexpr int MAX_PACKET=1024*1024;
__attribute__((noinline)) unsigned cpp_reject(const volatile PacketWords* p,unsigned packets){
 return packets>600||p->stream!=0||p->size<=0||p->size>MAX_PACKET||!p->data||p->pts==NOPTS||p->dts==NOPTS||p->duration<=0;
}
__attribute__((noinline)) unsigned cpp_mask(const volatile PacketWords* p,unsigned packets){
 unsigned mask=0;
 if(packets>600)mask|=1;
 if(p->stream!=0)mask|=2;
 if(p->size<=0)mask|=4;
 if(p->size>MAX_PACKET)mask|=8;
 if(!p->data)mask|=16;
 if(p->pts==NOPTS)mask|=32;
 if(p->dts==NOPTS)mask|=64;
 if(p->duration<=0)mask|=128;
 return mask;
}
struct Case {unsigned count=8,mask=0;PacketWords p;};
constexpr Case make_case(unsigned i){
 Case c{};
 switch(i){
 case 0:break; // valori reali dell'ottavo packet
 case 1:c.count=601;c.mask=1;break;
 case 2:c.p.stream=1;c.mask=2;break;
 case 3:c.p.size=0;c.mask=4;break;
 case 4:c.p.size=-1;c.mask=4;break;
 case 5:c.p.size=MAX_PACKET+1;c.mask=8;break;
 case 6:c.p.data=0;c.mask=16;break;
 case 7:c.p.pts=NOPTS;c.mask=32;break;
 case 8:c.p.dts=NOPTS;c.mask=64;break;
 case 9:c.p.duration=0;c.mask=128;break;
 case 10:c.p.duration=-1;c.mask=128;break;
 case 11:c.p.pts=NOPTS+1;break; // il solo precontrollo non rifiuta altri timestamp negativi
 case 12:c.p.dts=NOPTS+1;break;
 case 13:c.p.duration=0x80000000LL;break;
 case 14:c.p.duration=0x100000000LL;break;
 case 15:c.p.size=MAX_PACKET;break;
 case 16:c.p.size=1;c.p.duration=1;break;
 case 17:c.p.duration=NOPTS;c.mask=128;break;
 case 18:c.count=601;c.p.stream=1;c.p.size=MAX_PACKET+1;c.p.data=0;c.p.pts=NOPTS;c.p.dts=NOPTS;c.p.duration=0;c.mask=251;break;
 default:c.count=602;c.mask=1;break; // solo C++, non sequenza ottimizzata per il loop
 }
 return c;
}
constexpr unsigned CASES=20,ROUNDS=64;
bool verify_case(const Case& c,unsigned round,unsigned index,bool use_assembly){
 const volatile PacketWords* p=&c.p;
 const unsigned exact=use_assembly?KodiPacketPredicateExact(p,c.count):static_cast<unsigned>(c.mask!=0);
 const unsigned cpp=cpp_reject(p,c.count);
 const unsigned mask=cpp_mask(p,c.count);
 const unsigned expect=c.mask!=0;
 if(exact!=expect||cpp!=expect||mask!=c.mask){
  OSReport("CEMU_PACKET_PREDICATE_DIAG round=%u case=%u count=%u asm=%u cpp=%u mask=%u want=%u\n",round,index,c.count,exact,cpp,mask,c.mask);
  return false;
 }
 return true;
}
bool gate(){
 // Prima ripetere l'input esatto come nel loop originale (8 passaggi).
 // Ripetizioni addizionali forzano il backend caldo senza fissare una soglia Cemu.
 bool hot=true,matrix=true,cr_ok=true,uncertain_ok=true;
 for(unsigned round=0;round<ROUNDS&&hot;++round){
  for(unsigned count=1;count<=8&&hot;++count){
   Case c{};c.count=count;hot=verify_case(c,round,0,true);
  }
 }
 if(hot)OSReport("CEMU_PACKET_PREDICATE_HOT passes=512 actual_values=1 asm=1 cpp=1 mask=1\n");
 for(unsigned round=0;round<ROUNDS&&matrix;++round)for(unsigned i=0;i<CASES&&matrix;++i){
  auto c=make_case(i);matrix=verify_case(c,round,i,c.count<=601);
 }
 if(matrix)OSReport("CEMU_PACKET_PREDICATE_MATRIX rounds=64 cases=20 exact_asm_cases=19 all_bounds=1\n");
 const std::uint32_t highs[]={0,0,0,0,1,0x80000000u,0xffffffffu};
 const std::uint32_t lows[]={0,1,3600,0x80000000u,0,0,1};
 const unsigned reject[]={1,0,0,0,0,1,1};
 for(unsigned r=0;r<ROUNDS&&cr_ok;++r)for(unsigned i=0;i<7&&cr_ok;++i){
  const auto actual=KodiDurationPredicateExact(highs[i],lows[i]);
  std::uint32_t cr[2]={0,0};
  const auto traced=KodiDurationPredicateWithCR(highs[i],lows[i],cr);
  const unsigned expected_cr=highs[i]==0?2u:((highs[i]&0x80000000u)?8u:4u);
  // SO bit non fa parte del confronto: CR0 LT/GT/EQ soltanto.
  if(actual!=reject[i]||traced!=reject[i]||((cr[0]>>28)&14u)!=expected_cr||((cr[1]>>28)&14u)!=expected_cr){
   OSReport("CEMU_PACKET_PREDICATE_DIAG duration round=%u case=%u exact=%u traced=%u want=%u cr0=%x cr1=%x\n",r,i,actual,traced,reject[i],cr[0],cr[1]);cr_ok=false;
  }
 }
 if(cr_ok)OSReport("CEMU_PACKET_PREDICATE_CR rounds=64 cases=7 exact_branch=1 traced_branch=1 cr0=1\n");
 // BCLR legge lo stesso EQ lungo un successore a destinazione dinamica;
 // il confronto tracciato forza la materializzazione di tutti i bit CR.
 for(unsigned r=0;r<ROUNDS&&uncertain_ok;++r)for(unsigned i=0;i<7&&uncertain_ok;++i){
  const auto actual=KodiDurationPredicateUncertain(highs[i],lows[i]);
  std::uint32_t cr[2]={0,0};
  const auto traced=KodiDurationPredicateUncertainWithCR(highs[i],lows[i],cr);
  const unsigned expected_cr=highs[i]==0?2u:((highs[i]&0x80000000u)?8u:4u);
  if(actual!=reject[i]||traced!=reject[i]||((cr[0]>>28)&14u)!=expected_cr||((cr[1]>>28)&14u)!=expected_cr){
   OSReport("CEMU_PACKET_PREDICATE_DIAG uncertain round=%u case=%u exact=%u traced=%u want=%u cr0=%x cr1=%x\n",r,i,actual,traced,reject[i],cr[0],cr[1]);uncertain_ok=false;
  }
 }
 if(uncertain_ok)OSReport("CEMU_PACKET_PREDICATE_UNCERTAIN rounds=64 cases=7 bclr=1 traced=1 cr0=1\n");
 return hot&&matrix&&cr_ok&&uncertain_ok;
}
}
int main(){WHBProcInit();const bool ok=gate();OSReport("CEMU_PACKET_PREDICATE_%s rc=%d\n",ok?"PASS":"FAIL",ok?0:1);WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();return ok?0:1;}
