#!/usr/bin/env python3
"""Exercise the exact new predicate against narrow source-only boundary fixtures."""
import argparse,subprocess,tempfile
from pathlib import Path
from apply_readback_views_patch import PATH,NEW,OLD,NEW2,OLD2,ORIGINAL_BLOB,PATCHED_BLOB,blob
PREFIX=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
using uint32=uint32_t;
namespace Latte {
enum class E_GX2TILEMODE {TM_LINEAR_ALIGNED=1,TM_2D_TILED_THIN1=4,TM_LINEAR_SPECIAL=16};
enum class E_DIM {DIM_2D=1,DIM_2D_ARRAY=5};
enum class E_GX2SURFFMT{R8_G8_B8_A8_UNORM=1,OTHER=2};
}
constexpr unsigned GX2_RESFLAG_USAGE_COLOR_BUFFER=2;
using T=Latte::E_GX2TILEMODE; using D=Latte::E_DIM; using F=Latte::E_GX2SURFFMT;
struct Surface { T tileMode; D dim; unsigned aa,depth,width,height,imagePtr,pitch,resFlag; };
bool predicate(const Surface* srcSurface,const Surface* dstSurface,F srcFormat,F dstFormat,
 unsigned srcMip,unsigned dstMip,unsigned srcSlice,unsigned dstSlice){
'''
BODY=r'''
return linearColorReadback;
}
int main(){
 unsigned n=0;
 auto check=[&](bool ok){++n;assert(ok);};
 const auto fmt=F::R8_G8_B8_A8_UNORM;
 for(unsigned width:{32u,853u,854u,855u,864u}){
   Surface a{T::TM_LINEAR_ALIGNED,D::DIM_2D,0,1,width,480,0x1000,((width+63)/64)*64,0};
   Surface b{T::TM_LINEAR_SPECIAL,D::DIM_2D,0,1,width,480,0x2000,width,0};
   auto test=[&](Surface x,Surface y,F f=F::R8_G8_B8_A8_UNORM,F g=F::R8_G8_B8_A8_UNORM,
     unsigned sm=0,unsigned dm=0,unsigned ss=0,unsigned ds=0){return predicate(&x,&y,f,g,sm,dm,ss,ds);};
   check(test(a,b)==(width==854));
   Surface x=a,y=b;
   x.tileMode=T::TM_2D_TILED_THIN1;check(!test(x,b));x=a;
   y.tileMode=T::TM_LINEAR_ALIGNED;check(!test(a,y));y=b;
   x.dim=D::DIM_2D_ARRAY;check(!test(x,b));x=a;
   y.dim=D::DIM_2D_ARRAY;check(!test(a,y));y=b;
   x.aa=1;check(!test(x,b));x=a;
   y.aa=1;check(!test(a,y));y=b;
   x.depth=2;check(!test(x,b));x=a;
   y.depth=2;check(!test(a,y));y=b;
   check(!test(a,b,fmt,fmt,1));check(!test(a,b,fmt,fmt,0,1));
   check(!test(a,b,fmt,fmt,0,0,1));check(!test(a,b,fmt,fmt,0,0,0,1));
   x.width--;check(!test(x,b));x=a;
   y.height--;check(!test(a,y));y=b;
   x.width=y.width=0;check(!test(x,y));x=a;y=b;
   x.height=y.height=0;check(!test(x,y));x=a;y=b;
   check(!test(a,b,F::OTHER,F::OTHER));check(!test(a,b,fmt,F::OTHER));
   x.imagePtr=0;check(!test(x,b));x=a;
   y.imagePtr=0;check(!test(a,y));y=b;
   y.imagePtr=a.imagePtr;check(!test(a,y));y=b;
   x.pitch=width-1;check(!test(x,b));x=a;
   y.pitch=width-1;check(!test(a,y));y=b;
   x.resFlag=3;check(test(x,b)==(width==854));x=a;
   x.resFlag=1;check(!test(x,b));x=a;
   x.resFlag=2;check(!test(x,b));x=a;
   x.resFlag=4;check(!test(x,b));x=a;
   y.resFlag=1;check(!test(a,y));y=b;
   x.height=y.height=481;check(!test(x,y));
 }
 std::printf("CEMU_LINEAR_STAGING_SOURCE_PREDICATE_PASS cases=%u (no GPU execution)\n",n);
}
'''
def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);a=p.parse_args()
    raw=(a.source/PATH).read_bytes()
    if blob(raw)!=PATCHED_BLOB or raw.count(NEW)!=1 or blob(raw.replace(NEW2,OLD2,1).replace(NEW,OLD,1))!=ORIGINAL_BLOB:
        raise ValueError("Sorgente patch non corrispondente")
    # Le due eccezioni storiche 854 e il resto della copia sono byte-identici;
    # il ramo nuovo passa nello stesso readback+wait del ramo tiled precedente.
    original=raw.replace(NEW2,OLD2,1).replace(NEW,OLD,1)
    guard=b"if( isDynamicTexCopy && debugTestForceCPUCopy == false)"
    if original.count(guard)!=1 or raw.count(guard)!=1:
        raise ValueError("Filtro storico modificato")
    branch=b"LatteAsyncCommands_queueForceTextureReadback("
    first=raw.index(NEW)+len(NEW);end=raw.index(b"// send copy command to GPU",first)
    if branch not in raw[first:end] or b"LatteAsyncCommands_waitUntilAllProcessed();" not in raw[first:end] or b"debugTestForceCPUCopy = true;" not in raw[first:end]:
        raise ValueError("Readback GPU esistente non raggiungibile")
    exact=NEW[NEW.index(b"const bool linearColorReadback"):NEW.index(b";",NEW.index(b"const bool linearColorReadback"))+1].decode()
    with tempfile.TemporaryDirectory() as tmp:
        cpp=Path(tmp)/"predicate.cpp";exe=Path(tmp)/"predicate"
        cpp.write_text("#include <initializer_list>\n"+PREFIX+exact+"\n"+BODY)
        subprocess.run(["c++","-std=c++17","-Wall","-Wextra","-Werror",str(cpp),"-o",str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
if __name__=="__main__":main()
