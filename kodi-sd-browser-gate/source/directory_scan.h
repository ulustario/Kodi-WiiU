// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "directory_policy.h"
#include <coreinit/filesystem.h>
#include <whb/sdcard.h>
#include <array>
namespace kodi_sd_browser {
struct ScanResult {
 std::vector<Entry> selected;
 FSStatus add=FS_STATUS_FATAL_ERROR,open=FS_STATUS_FATAL_ERROR,end=FS_STATUS_FATAL_ERROR,
 close=FS_STATUS_FATAL_ERROR,remove=FS_STATUS_FATAL_ERROR;
 unsigned raw=0,name_rejected=0,type_rejected=0,bounds_rejected=0;uint8_t fixture_mask=0,dot_mask=0;
 bool duplicate=false,unexpected=false,limit=false;
 bool Complete()const{return add==FS_STATUS_OK&&open==FS_STATUS_OK&&end==FS_STATUS_END&&close==FS_STATUS_OK&&remove==FS_STATUS_OK&&
  !duplicate&&!unexpected&&!limit;}
};
// Chiamante possiede WHB mount; FS client e directory separati.
// Nessuna scrittura, ricorsione, risoluzione di link o percorso fornito dall'utente.
inline ScanResult ScanCanonical(){
 ScanResult s;alignas(64) FSClient client{};alignas(64) FSCmdBlock cmd{};
 s.add=FSAddClient(&client,FS_ERROR_FLAG_ALL);if(s.add!=FS_STATUS_OK)return s;
 FSInitCmdBlock(&cmd);FSDirectoryHandle handle{};
 s.open=FSOpenDir(&client,&cmd,"/vol/external01",&handle,FS_ERROR_FLAG_ALL);
 if(s.open==FS_STATUS_OK){
  constexpr std::array<const char*,4> names={"sample.mp4","malformed.mp4","tiny.mp4","oversize.mp4"};
  constexpr std::array<uint32_t,4> bytes={10061,64,4,MaxBytes+1};
  for(unsigned i=0;i<=MaxEntries;++i){
   FSDirectoryEntry entry{};s.end=FSReadDir(&client,&cmd,handle,&entry,FS_ERROR_FLAG_ALL);
   if(s.end!=FS_STATUS_OK)break;
   if(i==MaxEntries){s.limit=true;break;}
   ++s.raw;
   const auto* stop=static_cast<const char*>(std::memchr(entry.name,0,sizeof(entry.name)));
   if(!stop){s.unexpected=true;break;}
   if(std::strcmp(entry.name,".")==0||std::strcmp(entry.name,"..")==0){
    const uint8_t bit=entry.name[1]?2:1;
    if(s.dot_mask&bit)s.duplicate=true;
    s.dot_mask|=bit;++s.name_rejected;continue;
   }
   unsigned index=names.size();
   for(unsigned j=0;j<names.size();++j)if(std::strcmp(entry.name,names[j])==0){index=j;break;}
   if(index==names.size()){s.unexpected=true;break;}
   const uint8_t bit=uint8_t(1u<<index);
   if(s.fixture_mask&bit){s.duplicate=true;break;}
   s.fixture_mask|=bit;
   const auto flags=entry.info.flags;const auto size=entry.info.size;
   // WUT devoptab_fsa_utils.cpp: file esplicito o tipo assente con size>0.
   // Il diagnostico esclude comunque directory, link, encrypted, quote.
   const bool regular=!(flags&(FS_STAT_DIRECTORY|FS_STAT_LINK|FS_STAT_ENCRYPTED_FILE|FS_STAT_QUOTA))&&
      ((flags&FS_STAT_FILE)||size>0);
   if(size!=bytes[index]){s.unexpected=true;break;}
   switch(Add(s.selected,entry.name,sizeof(entry.name),regular,size)){
    case Verdict::Accept:break;
    case Verdict::Name:++s.name_rejected;break;
    case Verdict::Type:++s.type_rejected;break;
    case Verdict::Bounds:++s.bounds_rejected;break;
    case Verdict::Duplicate:s.duplicate=true;break;
    case Verdict::Limit:s.limit=true;break;
   }
   if(s.duplicate||s.limit)break;
  }
  s.close=FSCloseDir(&client,&cmd,handle,FS_ERROR_FLAG_ALL);
 }
 s.remove=FSDelClient(&client,FS_ERROR_FLAG_ALL);Sort(s.selected);return s;
}
}
