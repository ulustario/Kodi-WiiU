// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>
namespace kodi_sd_browser {
constexpr unsigned MaxEntries=64,MaxName=192;
constexpr uint32_t MinBytes=32,MaxBytes=16*1024*1024;
enum class Verdict {Accept,Name,Type,Bounds,Limit,Duplicate};
struct Entry {
 std::string name;uint32_t bytes;
 bool operator==(const Entry& o)const{return name==o.name&&bytes==o.bytes;}
};
inline bool SafeName(const char* name,size_t capacity){
 if(!name||!capacity)return false;
 const auto* stop=static_cast<const char*>(std::memchr(name,0,capacity));
 if(!stop)return false;
 const size_t n=size_t(stop-name);
 if(n<5||n>MaxName||std::memcmp(name+n-4,".mp4",4)!=0||name[0]=='.')return false;
 for(size_t i=0;i<n;++i){const unsigned char c=name[i];
  if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='_'||c=='-'))return false;
 }
 return true;
}
inline Verdict Add(std::vector<Entry>& entries,const char* name,size_t capacity,bool regular,uint32_t bytes){
 if(!SafeName(name,capacity))return Verdict::Name;
 if(!regular)return Verdict::Type;
 if(bytes<MinBytes||bytes>MaxBytes)return Verdict::Bounds;
 if(entries.size()>=MaxEntries)return Verdict::Limit;
 if(std::any_of(entries.begin(),entries.end(),[&](const Entry& x){return x.name==name;}))return Verdict::Duplicate;
 entries.push_back({name,bytes});return Verdict::Accept;
}
inline void Sort(std::vector<Entry>& entries){
 std::sort(entries.begin(),entries.end(),[](const Entry& a,const Entry& b){return a.name<b.name;});
}
}
