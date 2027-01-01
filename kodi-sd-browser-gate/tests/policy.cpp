// SPDX-License-Identifier: GPL-2.0-or-later
#include "directory_policy.h"
#include <cassert>
#include <cstdio>
using namespace kodi_sd_browser;
int main(){
 unsigned checked=0;
 for(unsigned i=1;i<256;++i){const char name[]={char(i),'a','.','m','p','4',0};
  const bool expected=(i>='a'&&i<='z')||(i>='A'&&i<='Z')||(i>='0'&&i<='9')||i=='_'||i=='-';
  assert(SafeName(name,sizeof(name))==expected);++checked;}
 for(const char* s: {"../sample.mp4","dir/sample.mp4","/sample.mp4","fs:sample.mp4",".sample.mp4","sample.MP4","sample.mp4\\","sample.mp4 ",".mp4","..mp4","sample%2f.mp4"}){
  assert(!SafeName(s,std::strlen(s)+1));++checked;}
 std::string max(188,'a');max+=".mp4";assert(SafeName(max.c_str(),max.size()+1));max.insert(0,"b");assert(!SafeName(max.c_str(),max.size()+1));checked+=2;
 const char bad[]={'a','.','m','p','4'};assert(!SafeName(bad,sizeof(bad)));++checked;
 std::vector<Entry> v;
 auto add=[&](const char* n,bool r,uint32_t bytes){++checked;return Add(v,n,std::strlen(n)+1,r,bytes);};
 assert(add("sample.mp4",true,10061)==Verdict::Accept);
 assert(add("oversize.mp4",true,MaxBytes+1)==Verdict::Bounds);
 assert(add("tiny.mp4",true,4)==Verdict::Bounds);
 assert(add("malformed.mp4",true,64)==Verdict::Accept);
 assert(add("sample.mp4",true,10061)==Verdict::Duplicate);
 assert(add("fake.mp4",false,10061)==Verdict::Type);
 Sort(v);assert(v.size()==2&&v[0].name=="malformed.mp4"&&v[1].name=="sample.mp4");++checked;
 while(v.size()<MaxEntries){auto name=std::to_string(v.size())+".mp4";assert(add(name.c_str(),true,MinBytes)==Verdict::Accept);}
 assert(add("limit.mp4",true,MinBytes)==Verdict::Limit);
 std::printf("KODI_SD_BROWSER_POLICY_PASS checks=%u\n",checked);
}
