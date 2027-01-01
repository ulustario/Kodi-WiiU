#!/usr/bin/env python3
"""Compile exact upstream and patched overwrite-mask functions against bounded CFG fixtures."""
import subprocess,sys,tempfile
from pathlib import Path
from apply_cr_patch import PATH,reverse
def body(raw):
 s=raw.decode()
 a=s.index("uint32 _PPCRecompiler_getCROverwriteMask(")
 b=s.index("void PPCRecompiler_removeRedundantCRUpdates(",a)
 return s[a:b]
patched=(Path(sys.argv[1])/PATH).read_bytes()
original=reverse(patched)
head=r'''
#include <cstdint>
#include <cassert>
#include <cstdio>
using uint32=uint32_t;
struct ppcImlGenContext_t { int segmentListCount; };
struct PPCRecImlSegment_t { uint32 crBitsWritten=0,crBitsInput=0,crBitsRead=0; bool nextSegmentIsUncertain=false; PPCRecImlSegment_t *nextSegmentBranchTaken=nullptr,*nextSegmentBranchNotTaken=nullptr; };
'''
test=r'''
int main(){
constexpr uint32 LT=1, GT=2, EQ=4;
ppcImlGenContext_t c{5}; PPCRecImlSegment_t root{}, taken{}, notTaken{};
root.nextSegmentBranchTaken=&taken; root.nextSegmentBranchNotTaken=&notTaken; root.crBitsRead=GT;
taken.crBitsRead=EQ; taken.crBitsInput=EQ; taken.nextSegmentIsUncertain=true;
notTaken.crBitsWritten=EQ;
auto old=old_code::PPCRecompiler_getCROverwriteMask(&c,&root), fix=fixed_code::PPCRecompiler_getCROverwriteMask(&c,&root);
assert(old==EQ && fix==0);
unsigned n=0,failures=0;
for(unsigned count=1;count<10;++count){c.segmentListCount=count; for(uint32 read=0;read<16;++read) for(uint32 written=0;written<16;++written) for(uint32 other=0;other<16;++other){
taken.crBitsRead=read; taken.crBitsInput=read; taken.crBitsWritten=written; notTaken.crBitsWritten=other;
uint32 w=old_code::PPCRecompiler_getCROverwriteMask(&c,&root), f=fixed_code::PPCRecompiler_getCROverwriteMask(&c,&root);
assert((f&read)==0); assert(f==0 || count<5); if(w&read) ++failures; ++n; }}
assert(n==36864 && failures>0);
/* Ordinary known successors must retain the old proven mask. */
taken.nextSegmentIsUncertain=false; taken.crBitsRead=0; taken.crBitsInput=0; taken.crBitsWritten=EQ; notTaken.crBitsWritten=EQ;
assert(old_code::PPCRecompiler_getCROverwriteMask(&c,&root)==EQ && fixed_code::PPCRecompiler_getCROverwriteMask(&c,&root)==EQ);
/* Actual PyList-like successor with MFCR read before both calls. */
taken.nextSegmentIsUncertain=true; notTaken.nextSegmentIsUncertain=true;
taken.crBitsRead=0xffffffffu; taken.crBitsInput=0; taken.crBitsWritten=0;
notTaken.crBitsRead=0xffffffffu; notTaken.crBitsInput=0; notTaken.crBitsWritten=0;
assert(old_code::PPCRecompiler_getCROverwriteMask(&c,&root)==7 && fixed_code::PPCRecompiler_getCROverwriteMask(&c,&root)==0);
printf("CEMU_CR_SOURCE_CFG_PASS cases=%u old_unsound=%u fixes_preserve_input=1 known_successors_unchanged=1 mfcr_before_bl=1\n",n,failures);
}
'''
with tempfile.TemporaryDirectory(prefix="cemu-cr-source-") as tmp:
 t=Path(tmp);source=t/"test.cpp";binary=t/"test"
 source.write_text(head+"namespace old_code {\n"+body(original)+"}\nnamespace fixed_code {\n"+body(patched)+"}\n"+test)
 subprocess.run(["c++","-std=c++17","-O2",str(source),"-o",str(binary)],check=True)
 subprocess.run([str(binary)],check=True)
