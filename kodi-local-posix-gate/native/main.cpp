// SPDX-License-Identifier: GPL-2.0-or-later
#include "filesystem/FileFactory.h"
#include "platform/posix/filesystem/PosixFile.h"
#include "URL.h"
#include "ServiceBroker.h"
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <whb/sdcard.h>
#include <array>
#include <cstring>
#include <memory>
#include <limits>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <cerrno>

#ifndef __WIIU__
#error "Native Wii U diagnostic only"
#endif
using namespace XFILE;
namespace {
constexpr char root[]="fs:/vol/external01/kodi-posix-gate.dir";
CURL local(const std::string& p){CURL u;u.SetFileName(p);return u;}
bool fail(const char* stage){OSReport("KODI_LOCAL_POSIX_FAIL stage=%s errno=%d\n",stage,errno);return false;}
bool absent(const std::string& p){struct stat s{};errno=0;return stat(p.c_str(),&s)==-1 && errno==ENOENT;}
bool gate(){
  if(mkdir(root,0700)!=0)return fail("exclusive_directory");
  const auto dir=std::string(root)+"/nested";
  const auto pa=std::string(root)+"/data.MP4",pb=std::string(root)+"/done.MP4";
  const CURL a=local(pa),b=local(pb),dr=local(dir);
  bool ok=true, own_dir=false;
  std::unique_ptr<IFile> f;
  do {
#define CHECK(x,s) if(!(x)){ok=fail(s);break;}
    CHECK(mkdir(dir.c_str(),0700)==0,"nested_directory");own_dir=true;
    CHECK(a.GetFileType()=="mp4","url_type");
    unsigned rejected=0;
    for(const char* proto:{"smb","http","https","zip","plugin","special","filex"}){
      CURL bad=a;bad.SetProtocol(proto);std::unique_ptr<IFile> tmp(CFileFactory::CreateLoader(bad));
      if(!tmp)++rejected;
    }
    CURL bad=a;bad.SetHostName("synthetic.invalid");
    { std::unique_ptr<IFile> tmp(CFileFactory::CreateLoader(bad));if(!tmp)++rejected; }
    bad=local(std::string(root)+"/../outside");
    { std::unique_ptr<IFile> tmp(CFileFactory::CreateLoader(bad));if(!tmp)++rejected; }
    CHECK(rejected==9,"reject_urls");
    f.reset(CFileFactory::CreateLoader(a));
    CHECK(dynamic_cast<CPosixFile*>(f.get())!=nullptr && !f->Exists(a),"factory");
    CHECK(!f->Open(bad),"direct_reject");
    CHECK(absent(pa)&&absent(pb),"paths_initially_absent");
    CHECK(f->OpenForWrite(a,false),"open_write");
    struct __stat64 st{};
    CHECK(f->Stat(&st)==0&&st.st_size==0&&st.st_blocks==0&&S_ISREG(st.st_mode),"empty_fstat");
    CHECK(f->Stat(a,&st)==0&&st.st_size==0&&st.st_blocks==0&&S_ISREG(st.st_mode),"empty_stat");
    OSReport("KODI_LOCAL_POSIX_EMPTY size=0 blocks=0 fstat=1 stat=1\n");
    std::array<uint8_t,64> bytes{},out{};for(unsigned i=0;i<64;i++) bytes[i]=uint8_t(i*53+7);
    CHECK(f->Write(bytes.data(),bytes.size())==64,"write");
    f->Flush();
    CHECK(f->GetLength()==64&&f->GetPosition()==64,"position_size");
    CHECK(f->Seek(0)==0&&f->Read(out.data(),out.size())==64&&out==bytes,"read");
    CHECK(f->Read(out.data(),1)==0&&f->Seek(11)==11,"eof");
    CHECK(f->Seek(-12,SEEK_CUR)==-1&&f->GetPosition()==11,"negative");
    CHECK(f->Seek(std::numeric_limits<int64_t>::min(),SEEK_CUR)==-1&&f->GetPosition()==11,"min64");
    CHECK(f->Seek(0x100000000LL)==-1&&f->GetPosition()==11,"over32");
    CHECK(f->Seek(-65,SEEK_END)==-1&&f->GetPosition()==11,"end_negative");
    uint8_t actual=0;
    CHECK(f->Read(&actual,1)==1&&actual==bytes[11]&&f->GetPosition()==12&&f->Seek(11)==11,"cursor_read_after_reject");
    errno=0;
    CHECK(f->Truncate(31)==-1&&errno==ENOTSUP&&f->GetLength()==64&&f->GetPosition()==11,"truncate_explicit_unsupported");
    CHECK(f->Stat(&st)==0&&st.st_size==64&&st.st_blocks==1&&S_ISREG(st.st_mode),"written_fstat");
    CHECK(f->Stat(a,&st)==0&&st.st_size==64&&st.st_blocks==1&&S_ISREG(st.st_mode),"written_stat");
    OSReport("KODI_LOCAL_POSIX_WRITTEN size=64 blocks=1 fstat=1 stat=1 bounds=4 cursor=11 actual_byte=1 truncate_unsupported=1\n");
    f->Close();
    CHECK(f->Exists(a)&&absent(pb)&&f->Rename(a,b),"rename");
    CHECK(absent(pa)&&f->Exists(b)&&f->Open(b),"reopen");
    CHECK(f->Read(out.data(),64)==64&&out==bytes&&f->Read(out.data(),1)==0&&f->Write(bytes.data(),1)<0,"reopen_bytes_readonly");
    f->Close();
    CHECK(f->Delete(b)&&absent(pb),"delete");
    CHECK(f->Stat(dr,&st)==0&&S_ISDIR(st.st_mode)&&!f->Exists(dr),"directory_stat");
    OSReport("KODI_LOCAL_POSIX_IO factory=original_local posix=original io=64 eof=1 rename=1 delete=1 negatives=9 direct_reject=1\n");
#undef CHECK
  }while(false);
  if(f)f->Close();
  f.reset();
  for(const auto& p:{pa,pb})if(!absent(p)&&(unlink(p.c_str())!=0||!absent(p)))ok=fail("cleanup_file");
  if(own_dir&&(rmdir(dir.c_str())!=0||!absent(dir)))ok=fail("cleanup_nested");
  if(rmdir(root)!=0||!absent(root))ok=fail("cleanup_root");
  if(ok)OSReport("KODI_LOCAL_POSIX_CLEANUP files=0 dirs=0\n");
  return ok;
}
}
int main(){
  WHBProcInit();
  CServiceBroker::CreateLogging();
  bool ok=CServiceBroker::IsLoggingUp();
  if(ok&&WHBMountSdCard()){
    const char* path=WHBGetSdCardMountPath();
    if(path&&std::strcmp(path,"/vol/external01")==0){
      OSReport("KODI_LOCAL_POSIX_MOUNT actual=1\n");ok=gate();
    }else ok=fail("mount_path");
    const bool unmounted=WHBUnmountSdCard();
    OSReport("KODI_LOCAL_POSIX_UNMOUNT actual=%u\n",unsigned(unmounted));ok=ok&&unmounted;
  }else ok=fail("mount_or_logging");
  CServiceBroker::DestroyLogging();ok=ok&&!CServiceBroker::IsLoggingUp();
  OSReport("KODI_LOCAL_POSIX_%s rc=%d logging_destroyed=%u\n",ok?"PASS":"FAIL",ok?0:1,unsigned(!CServiceBroker::IsLoggingUp()));
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();return ok?0:1;
}
