// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "../source/packet_bounds.h"
#include <cstdint>
#include <cstring>
#include <limits>
namespace kodi_local_file_playback::packet_bounds_test {
struct Result {unsigned checks=0;std::uint32_t actual=0,expected=0;bool ok=true;};
constexpr std::int64_t NOPTS=std::numeric_limits<std::int64_t>::min();
inline std::uint64_t next(std::uint64_t& x){x^=x<<13;x^=x>>7;x^=x<<17;return x;}
inline std::int64_t signed64(std::uint64_t x){std::int64_t v=0;std::memcpy(&v,&x,sizeof(v));return v;}
inline std::int32_t signed32(std::uint32_t x){std::int32_t v=0;std::memcpy(&v,&x,sizeof(v));return v;}
inline bool check(Result& r,unsigned count,int stream,int bytes,bool data,std::int64_t pts,std::int64_t dts,std::int64_t duration){
 ++r.checks;
 // Oracle indipendente: predicati signed64 e limiti originali, non usa helper di produzione.
 std::uint32_t want=0;
 if(count>600)want|=1;
 if(stream!=0)want|=2;
 if(bytes<=0)want|=4;
 if(bytes>1024*1024)want|=8;
 if(!data)want|=16;
 if(pts==NOPTS)want|=32;
 if(dts==NOPTS)want|=64;
 if(duration<=0)want|=128;
 const bool original=count>600||stream!=0||bytes<=0||bytes>1024*1024||!data||pts==NOPTS||dts==NOPTS||duration<=0;
 const std::uint32_t actual=packet_bounds::InputMask(count,stream,bytes,data,pts,dts,duration);
 if(actual!=want||((actual!=0)!=original)){r.actual=actual;r.expected=want;r.ok=false;return false;}
 return true;
}
inline Result Run(){
 static_assert(sizeof(unsigned)==4&&sizeof(int)==4);
 Result r{};
 // Valori effettivi del packet 8 che il ramo JIT rifiutava senza motivo.
 if(!check(r,8,0,1641,true,25200,25200,3600))return r;
 const std::int64_t ts[]={NOPTS,NOPTS+1,-1,0,1,25200,0x80000000LL,0x100000000LL,std::numeric_limits<std::int64_t>::max()};
 for(const auto pts:ts)for(const auto dts:ts)for(const auto dur:ts)
   if(!check(r,8,0,1641,true,pts,dts,dur))return r;
 const unsigned counts[]={0,1,8,600,601,602,std::numeric_limits<unsigned>::max()};
 const int streams[]={-1,0,1};
 const int sizes[]={std::numeric_limits<int>::min(),-1,0,1,1641,1024*1024,1024*1024+1,std::numeric_limits<int>::max()};
 for(const auto count:counts)for(const auto stream:streams)for(const auto bytes:sizes)for(unsigned data=0;data<2;++data)
   if(!check(r,count,stream,bytes,data!=0,25200,25200,3600))return r;
 std::uint64_t rng=UINT64_C(0x8d99a2e68bcf7e13);
 for(unsigned i=0;i<100000;++i){
   const auto a=next(rng),b=next(rng),c=next(rng),d=next(rng),e=next(rng),f=next(rng);
   if(!check(r,static_cast<unsigned>(a),signed32(static_cast<std::uint32_t>(b)),signed32(static_cast<std::uint32_t>(c)),
             (d&1)!=0,signed64(d),signed64(e),signed64(f)))return r;
 }
 return r;
}
}
