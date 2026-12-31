// SPDX-License-Identifier: GPL-2.0-or-later
#include "reader_probe.hpp"
#include "guilib/XBTFReader.h"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdint>
#include <limits>
#include <string>
namespace kodi_xbt_probe {
namespace {
constexpr unsigned char clockBytes[]={32,64,255,255,32,255,64,255,255,64,32,255,
             255,255,32,128,64,255,255,64,192,192,192,0};
constexpr unsigned char anim0Bytes[]={0,0,255,255,0,255,0,255,255,0,0,255,255,255,255,255};
constexpr unsigned char anim1Bytes[]={10,20,30,40,50,60,70,80,90,100,110,120,130,140,150,160};
struct Expected {
  const char* label;uint32_t width,height,format,duration;uint64_t offset;
  const unsigned char* data;size_t bytes;
};
constexpr Expected frames[]={
  {"clock",3,2,0x10,0,657,clockBytes,sizeof(clockBytes)},
  {"animation0",2,2,0x10010,17,681,anim0Bytes,sizeof(anim0Bytes)},
  {"animation1",2,2,0x10,33,697,anim1Bytes,sizeof(anim1Bytes)}
};
constexpr uint64_t headerBytes=657;
constexpr const char* negatives[]={
  "bad-magic.xbt","bad-version.xbt","truncated-header.xbt","truncated-payload.xbt",
  "overflow-files.xbt","overflow-frames.xbt","duplicate-path.xbt","before-header.xbt",
  "offset64.xbt","packed64.xbt","zero-width.xbt"
};
constexpr unsigned char guard=0xa5;
struct Test {
  Output out;unsigned checks=0,failed=0;
  bool check(const std::string& name,bool passed){
    ++checks;if(!passed)++failed;
    out("KODI_XBT_CHECK "+name+" "+(passed?"PASS":"FAIL"));return passed;
  }
};
uint32_t fnv(const unsigned char* data,size_t n) {
  uint32_t h=2166136261u;for(size_t i=0;i<n;++i){h^=data[i];h*=16777619u;}return h;
}
bool guarded(const std::array<unsigned char,32>& b,size_t begin=0) {
  return std::all_of(b.begin()+begin,b.end(),[](auto v){return v==guard;});
}
void frame(Test& test,CXBTFReader& reader,const CXBTFFrame& actual,const Expected& expected) {
  std::array<unsigned char,32> bytes;bytes.fill(guard);
  const bool fields=actual.GetWidth()==expected.width&&actual.GetHeight()==expected.height
      &&actual.GetFormat(true)==static_cast<XB_FMT>(expected.format)
      &&actual.GetFormat()==XB_FMT_A8R8G8B8&&actual.GetOffset()==expected.offset
      &&actual.GetPackedSize()==expected.bytes&&actual.GetUnpackedSize()==expected.bytes
      &&actual.GetDuration()==expected.duration&&!actual.IsPacked()
      &&actual.HasAlpha()==((expected.format&XB_FMT_OPAQUE)==0);
  const bool loaded=fields&&reader.Load(actual,bytes.data());
  const bool payload=loaded&&std::equal(expected.data,expected.data+expected.bytes,bytes.begin())
      &&guarded(bytes,expected.bytes);
  char report[300];
  std::snprintf(report,sizeof(report),
    "KODI_XBT_FRAME name=%s w=%u h=%u fmt=%08x packed=%llu unpacked=%llu offset=%llu duration=%u alpha=%u fnv=%08x loaded=%u",
    expected.label,actual.GetWidth(),actual.GetHeight(),static_cast<unsigned>(actual.GetFormat(true)),
    static_cast<unsigned long long>(actual.GetPackedSize()),static_cast<unsigned long long>(actual.GetUnpackedSize()),
    static_cast<unsigned long long>(actual.GetOffset()),actual.GetDuration(),
    static_cast<unsigned>(actual.HasAlpha()),fnv(bytes.data(),expected.bytes),static_cast<unsigned>(loaded));
  test.out(report);
  test.check(std::string("frame_")+expected.label,fields&&payload);
}
}
bool Run(const std::string& directory,Output output) {
  Test test{output};
  CXBTFReader reader;
  const std::string valid=directory+"/valid.xbt";
  const bool opened=reader.Open(valid);
  test.check("open_valid",opened&&reader.IsOpen());
  test.check("header",opened&&reader.GetHeaderSize()==headerBytes);
  test.check("files",opened&&reader.GetFiles().size()==2&&reader.Exists("textures/clock.png")
       &&reader.Exists("textures/animation.gif")&&!reader.Exists("missing.png"));
  CXBTFFile clock,anim;
  const bool clockFound=opened&&reader.Get("textures/clock.png",clock)&&clock.GetFrames().size()==1;
  const bool animFound=opened&&reader.Get("textures/animation.gif",anim)&&anim.GetFrames().size()==2;
  test.check("clock_entry",clockFound&&clock.GetPath()=="textures/clock.png"&&clock.GetLoop()==0
       &&clock.GetPackedSize()==24&&clock.GetUnpackedSize()==24);
  test.check("animation_entry",animFound&&anim.GetPath()=="textures/animation.gif"&&anim.GetLoop()==3
       &&anim.GetPackedSize()==32&&anim.GetUnpackedSize()==32);
  for(unsigned i=0;i<3;i++){
    const bool present=i==0?clockFound:animFound;
    if(present)frame(test,reader,i==0?clock.GetFrames()[0]:anim.GetFrames()[i-1],frames[i]);
    else test.check(std::string("frame_")+frames[i].label,false);
  }
  std::array<unsigned char,32> scratch;scratch.fill(guard);
  CXBTFFrame saved;
  if(clockFound)saved=clock.GetFrames()[0];
  CXBTFFrame bad=saved;bad.SetOffset(0x100000001ull);
  test.check("load_offset64",clockFound&&!reader.Load(bad,scratch.data())&&guarded(scratch));
  bad=saved;bad.SetOffset(9);
  test.check("load_before_header",clockFound&&!reader.Load(bad,scratch.data())&&guarded(scratch));
  bad=saved;bad.SetPackedSize(std::numeric_limits<uint64_t>::max());
  test.check("load_packed64",clockFound&&!reader.Load(bad,scratch.data())&&guarded(scratch));
  test.check("load_null",clockFound&&!reader.Load(saved,nullptr));
  test.check("reopen",reader.Open(valid)&&reader.IsOpen()&&reader.GetFiles().size()==2);
  for(const char* name:negatives){
    const bool rejected=!reader.Open(directory+"/"+name);
    test.check(std::string("reject_")+name,rejected&&!reader.IsOpen()&&reader.GetFiles().empty()
        &&reader.GetLastModificationTimestamp()==0);
  }
  test.check("reject_missing",!reader.Open(directory+"/not-there.xbt")&&!reader.IsOpen()
       &&reader.GetFiles().empty());
  test.check("recover_valid",reader.Open(valid)&&reader.IsOpen()&&reader.GetHeaderSize()==headerBytes);
  const bool recovered=reader.Load(saved,scratch.data())&&std::equal(clockBytes,clockBytes+sizeof(clockBytes),scratch.begin())
       &&guarded(scratch,sizeof(clockBytes));
  test.check("recover_payload",recovered);
  reader.Close();scratch.fill(guard);
  test.check("close",!reader.IsOpen()&&reader.GetFiles().empty()&&reader.GetLastModificationTimestamp()==0
       &&!reader.Load(saved,scratch.data())&&guarded(scratch));
  char report[150];std::snprintf(report,sizeof(report),"KODI_XBT_RESULT checks=%u failure=%u",test.checks,test.failed);
  test.out(report);
  return test.failed==0&&test.checks==28;
}
}
