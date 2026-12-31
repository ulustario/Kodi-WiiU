// SPDX-License-Identifier: GPL-2.0-or-later
#include "unpack_probe.hpp"
#include "guilib/XBTFReader.h"
#include "guilib/TextureBundleXBT.h"
#include <algorithm>
#include <array>
#include <cstdio>
namespace kodi_xbt_probe {
namespace {
constexpr unsigned char raw[]={32,64,255,255,32,255,64,255,255,64,32,255,255,255,32,128,64,255,255,64,192,192,192,0};
constexpr std::array<unsigned char,16> stripe={0,0,255,255,0,255,0,255,255,0,0,255,255,255,255,255};
uint32_t fnv(const std::vector<uint8_t>& v){uint32_t h=2166136261u;for(auto b:v){h^=b;h*=16777619u;}return h;}
struct Test{
 Output out;unsigned checks=0,failed=0;
 void check(const std::string& n,bool ok){++checks;if(!ok)++failed;out("KODI_UNPACK_CHECK "+n+" "+(ok?"PASS":"FAIL"));}
 void payload(const std::string& n,const std::vector<uint8_t>& data){
  char b[128];std::snprintf(b,sizeof(b),"KODI_UNPACK_PAYLOAD %s bytes=%u fnv=%08x",n.c_str(),static_cast<unsigned>(data.size()),fnv(data));out(b);
 }
};
bool get(CXBTFReader& reader,const std::string& path,const char* name,CXBTFFrame& frame){
 CXBTFFile entry;
 if(!reader.Open(path)||!reader.Get(name,entry)||entry.GetFrames().size()!=1)return false;
 frame=entry.GetFrames()[0];return true;
}
}
bool Unpack(const std::string& directory,Output out){
 Test t{out};CXBTFReader reader;CXBTFFrame frame;
 bool opened=get(reader,directory+"/valid.xbt","textures/clock.png",frame);
 t.check("raw_open",opened&&!frame.IsPacked()&&frame.GetPackedSize()==sizeof(raw));
 auto data=opened?CTextureBundleXBT::UnpackFrame(reader,frame):std::vector<uint8_t>{};
 t.payload("raw",data);t.check("raw_bytes",data.size()==sizeof(raw)&&std::equal(data.begin(),data.end(),raw));
 opened=get(reader,directory+"/packed-valid.xbt","textures/stripes.png",frame);
 t.check("packed_open",opened&&frame.IsPacked()&&frame.GetWidth()==8&&frame.GetHeight()==8&&frame.GetUnpackedSize()==256&&frame.GetPackedSize()<256);
 data=opened?CTextureBundleXBT::UnpackFrame(reader,frame):std::vector<uint8_t>{};
 t.payload("packed",data);
 bool match=data.size()==256;
 for(size_t n=0;n<data.size();++n)match=match&&data[n]==stripe[n%stripe.size()];
 t.check("packed_bytes",match);
 const CXBTFFrame good=frame;
 for(const char* name:{"packed-truncated.xbt","packed-corrupt.xbt","packed-size-small.xbt","packed-size-large.xbt"}){
  opened=get(reader,directory+"/"+name,"textures/stripes.png",frame);
  t.check(std::string("open_")+name,opened&&frame.IsPacked());
  auto rejected=opened?CTextureBundleXBT::UnpackFrame(reader,frame):std::vector<uint8_t>{255};
  t.check(std::string("reject_")+name,rejected.empty());
 }
 opened=get(reader,directory+"/packed-valid.xbt","textures/stripes.png",frame);
 t.check("recover_open",opened);
 CXBTFFrame bad=good;bad.SetOffset(9);
 t.check("invalid_offset",opened&&CTextureBundleXBT::UnpackFrame(reader,bad).empty());
 data=opened?CTextureBundleXBT::UnpackFrame(reader,frame):std::vector<uint8_t>{};
 t.payload("recover",data);
 t.check("recover_bytes",data.size()==256&&fnv(data)==0xdeb16045u);
 reader.Close();
 t.check("closed_reader",CTextureBundleXBT::UnpackFrame(reader,good).empty()&&!reader.IsOpen());
 char b[128];std::snprintf(b,sizeof(b),"KODI_UNPACK_RESULT checks=%u failure=%u",t.checks,t.failed);out(b);
 return t.checks==16&&t.failed==0;
}
}
