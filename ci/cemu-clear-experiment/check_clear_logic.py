#!/usr/bin/env python3
"""Prova host del flusso reale estratto: conta chiamate, non simula GPU né pixel."""
from pathlib import Path
import subprocess
import sys
import tempfile
from apply_clear_patch import PATH,ORIGINAL_BLOB,PATCHED_BLOB,OLD,NEW,blob

def function(raw,name):
    text=raw.decode()
    begin=text.index("void LatteRenderTarget_applyTextureColorClear(")
    end=text.index("void LatteRenderTarget_applyTextureDepthClear(",begin)
    return text[begin:end].replace("LatteRenderTarget_applyTextureColorClear",name,1)

def main(root):
    patched=(root/PATH).read_bytes()
    if blob(patched)!=PATCHED_BLOB or patched.count(NEW)!=1:
        raise ValueError("Sorgente patchato non verificato")
    original=patched.replace(NEW,OLD,1)
    if blob(original)!=ORIGINAL_BLOB:raise ValueError("Sorgente originale non ricostruibile")
    pre=r"""
#include <cstdint>
#include <cstdio>
using uint32=uint32_t;using uint64=uint64_t;
namespace Latte {
enum class E_HWTILEMODE {TM_LINEAR_ALIGNED,TM_OTHER};
enum class E_DIM {DIM_2D,DIM_2D_ARRAY,DIM_3D};
}
enum class LogType {Force};
struct LatteTexture;
struct LatteTextureView {LatteTexture* baseTexture{};int format=1;int firstSlice=0;int firstMip=0;};
struct LatteTexture {
 bool isDepth=false,enableReadback=true;
 Latte::E_HWTILEMODE tileMode=Latte::E_HWTILEMODE::TM_LINEAR_ALIGNED;
 Latte::E_DIM dim=Latte::E_DIM::DIM_2D;
 int depth=1,format=1;
 struct {bool hasResolutionOverwrite=false;} overwriteInfo;
 LatteTextureView* baseView{};
};
struct Counters {unsigned clear=0,mark=0,track=0,queue=0,depthLog=0;bool arguments=true;};
static Counters counts;
static LatteTexture* expectedTex;
static uint32 expectedSlice,expectedMip;
static LatteTextureView* expectedView;
struct Renderer {
 void texture_clearColorSlice(LatteTexture* t,uint32 s,uint32 m,float r,float g,float b,float a){
   ++counts.clear;
   counts.arguments=counts.arguments&&t==expectedTex&&s==expectedSlice&&m==expectedMip&&
        r==.2f&&g==.4f&&b==.6f&&a==.8f;
 }
};
Renderer renderer;Renderer* g_renderer=&renderer;
void cemuLog_logDebug(LogType,const char*){++counts.depthLog;}
void LatteTexture_MarkDynamicTextureAsChanged(LatteTextureView* v,uint32 s,uint32 m,uint64 event){
 ++counts.mark;counts.arguments=counts.arguments&&v==expectedView&&s==expectedSlice&&m==expectedMip&&event==123;
}
void LatteTexture_TrackTextureGPUWrite(LatteTexture* t,uint32 s,uint32 m,uint64 event){
 ++counts.track;counts.arguments=counts.arguments&&t==expectedTex&&s==expectedSlice&&m==expectedMip&&event==123;
}
void LatteTextureReadback_Initate(LatteTextureView* v){
 ++counts.queue;counts.arguments=counts.arguments&&v==expectedView;
}
"""
    post=r"""
int main(){
 unsigned fails=0;
 for(unsigned i=0;i<14;i++){
   LatteTexture t,other;LatteTextureView v;v.baseTexture=&t;t.baseView=&v;
   uint32 slice=0,mip=0;
   switch(i){
     case 1:t.enableReadback=false;break;
     case 2:t.tileMode=Latte::E_HWTILEMODE::TM_OTHER;break;
     case 3:t.dim=Latte::E_DIM::DIM_2D_ARRAY;break;
     case 4:t.dim=Latte::E_DIM::DIM_3D;break;
     case 5:t.depth=2;break;
     case 6:t.overwriteInfo.hasResolutionOverwrite=true;break;
     case 7:slice=1;break;
     case 8:mip=1;break;
     case 9:v.baseTexture=&other;break;
     case 10:v.format=2;break;
     case 11:v.firstSlice=1;break;
     case 12:v.firstMip=1;break;
     case 13:t.isDepth=true;break;
   }
   expectedTex=&t;expectedView=&v;expectedSlice=slice;expectedMip=mip;
   counts={};Original(&t,slice,mip,.2f,.4f,.6f,.8f,123);const auto original=counts;
   counts={};Patched(&t,slice,mip,.2f,.4f,.6f,.8f,123);const auto patched=counts;
   const bool stable=patched.clear==original.clear&&patched.depthLog==original.depthLog&&
     patched.arguments&&original.arguments;
   const bool actual=i==0?patched.mark==0&&patched.track==1&&patched.queue==1:
     patched.mark==original.mark&&patched.track==original.track&&patched.queue==original.queue;
   if(!stable||!actual)++fails;
 }
 std::printf("CEMU_LINEAR_CLEAR_LOGIC_HOST checks=14 failure=%u (solo chiamate; GPU non verificata)\n",fails);
 return fails?1:0;
}
"""
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"test.cpp"
        path.write_text(pre+function(original,"Original")+function(patched,"Patched")+post)
        program=Path(d)/"test"
        subprocess.run(["c++","-std=c++17","-Wall","-Wextra","-Werror",str(path),"-o",str(program)],check=True)
        subprocess.run([str(program)],check=True)

if __name__=="__main__":main(Path(sys.argv[1]))
