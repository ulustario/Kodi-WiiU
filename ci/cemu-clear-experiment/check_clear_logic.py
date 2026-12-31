#!/usr/bin/env python3
"""Prova host della selezione reale della vista autorevole: solo chiamate."""
from pathlib import Path
import subprocess
import sys
import tempfile
from apply_clear_patch import PATH,ORIGINAL_BLOB,PATCHED_BLOB,ANCHORS,blob

def function(raw,name,next_name):
    text=raw.decode()
    begin=text.index(name)
    end=text.index(next_name,begin+1)
    return text[begin:end]

def main(root):
    patched=(root/PATH).read_bytes()
    if blob(patched)!=PATCHED_BLOB:raise ValueError("Sorgente patchato non verificato")
    original=patched
    for old,new in reversed(ANCHORS):
        if original.count(new)!=1:raise ValueError("Ancora non verificata")
        original=original.replace(new,old,1)
    if blob(original)!=ORIGINAL_BLOB:raise ValueError("Sorgente originale non ricostruibile")
    per_alias="void LatteRenderTarget_applyTextureColorClear("
    next_alias="void LatteRenderTarget_applyTextureDepthClear("
    if function(original,per_alias,next_alias)!=function(patched,per_alias,next_alias):
        raise ValueError("Clear di ciascun alias modificato")
    helper=function(patched,"static void LatteRenderTarget_scheduleColorClearReadback(",per_alias)
    pre=r"""
#include <cstdint>
#include <cstdio>
using uint32=uint32_t;using uint64=uint64_t;using MPTR=uint32_t;
namespace Latte {
enum class E_HWTILEMODE {TM_LINEAR_ALIGNED,TM_OTHER};
enum class E_DIM {DIM_2D,DIM_2D_ARRAY,DIM_3D};
enum class E_GX2SURFFMT {RGBA8,OTHER};
}
using Tile=Latte::E_HWTILEMODE;using Dim=Latte::E_DIM;using Format=Latte::E_GX2SURFFMT;
struct LatteTexture;
struct LatteTextureView {LatteTexture* baseTexture{};Format format=Format::RGBA8;uint32 firstSlice=0,firstMip=0;};
struct LatteTexture {
 bool isDepth=false,enableReadback=true;
 Tile tileMode=Tile::TM_LINEAR_ALIGNED;
 Dim dim=Dim::DIM_2D;
 uint32 depth=1,width=32,height=32,pitch=64;
 MPTR physAddress=0x10000;
 Format format=Format::RGBA8;
 struct {bool hasResolutionOverwrite=false;} overwriteInfo;
};
struct Counters {unsigned lookup=0,track=0,queue=0;bool arguments=true;};
static Counters counts;
static LatteTextureView* requested=nullptr;
static LatteTextureView* exactView=nullptr;
static LatteTextureView* aliasView=nullptr;
static bool forceAlias=false;
static bool noView=false;
struct LatteTextureViewLookupCache {
 static LatteTextureView* lookupSliceEx(MPTR p,uint32 w,uint32 h,uint32 pitch,uint32 mip,uint32 slice,Format f,bool depth){
   ++counts.lookup;
   counts.arguments=counts.arguments&&p==0x10000&&w==32&&h==32&&pitch==64&&mip==0&&slice==0&&f==Format::RGBA8&&!depth;
   if(noView)return nullptr;
   if(forceAlias)return aliasView;
   // Modello host della risposta del lookup: due alias, il primo non
   // coincide con l'estensione richiesta. Nessuna GPU o pixel fittizi.
   for(auto* v:{aliasView,exactView})if(v&&v->baseTexture&&v->baseTexture->width==w&&v->baseTexture->height==h)
      return v;
   return requested;
 }
};
void LatteTexture_TrackTextureGPUWrite(LatteTexture* t,uint32 s,uint32 m,uint64 event){
 ++counts.track;counts.arguments=counts.arguments&&requested&&t==requested->baseTexture&&s==0&&m==0&&event==123;
}
void LatteTextureReadback_Initate(LatteTextureView* v){
 ++counts.queue;counts.arguments=counts.arguments&&v==requested;
}
"""
    post=r"""
int main(){
 unsigned fails=0;
 for(unsigned i=0;i<22;i++){
   LatteTexture t,alias;alias.width=16;alias.height=16;
   LatteTextureView v,foreign;v.baseTexture=&t;foreign.baseTexture=&alias;
   exactView=&v;aliasView=&foreign;requested=&v;forceAlias=false;noView=false;
   Tile tile=Tile::TM_LINEAR_ALIGNED;uint32 slice=0,mip=0,numSlices=1;
   switch(i){
     case 1:tile=Tile::TM_OTHER;break;
     case 2:slice=1;break;
     case 3:mip=1;break;
     case 4:numSlices=2;break;
     case 5:noView=true;break;
     case 6:forceAlias=true;foreign.baseTexture=nullptr;break;
     case 7:t.isDepth=true;break;
     case 8:t.enableReadback=false;break;
     case 9:t.tileMode=Tile::TM_OTHER;break;
     case 10:t.dim=Dim::DIM_2D_ARRAY;break;
     case 11:t.depth=2;break;
     case 12:t.overwriteInfo.hasResolutionOverwrite=true;break;
     case 13:t.physAddress=0x20000;break;
     case 14:t.width=16;break;
     case 15:t.height=16;break;
     case 16:t.pitch=128;break;
     case 17:t.format=Format::OTHER;break;
     case 18:v.format=Format::OTHER;break;
     case 19:v.firstSlice=1;break;
     case 20:v.firstMip=1;break;
     case 21:forceAlias=true;break;
   }
   counts={};
   LatteRenderTarget_scheduleColorClearReadback(0x10000,Format::RGBA8,tile,32,32,64,slice,mip,numSlices,123);
   const unsigned lookups=i>=1&&i<=4?0:1;
   if(!counts.arguments||counts.lookup!=lookups||
       counts.track!=(i==0?1u:0u)||counts.queue!=(i==0?1u:0u))++fails;
 }
 std::printf("CEMU_LINEAR_CLEAR_AUTHORITY_HOST checks=22 failure=%u (solo chiamate; GPU non verificata)\n",fails);
 return fails?1:0;
}
"""
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"test.cpp"
        path.write_text("#include <initializer_list>\n"+pre+helper+post)
        program=Path(d)/"test"
        subprocess.run(["c++","-std=c++17","-Wall","-Wextra","-Werror",str(path),"-o",str(program)],check=True)
        subprocess.run([str(program)],check=True)

if __name__=="__main__":main(Path(sys.argv[1]))
