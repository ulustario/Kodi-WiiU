// SPDX-License-Identifier: GPL-2.0-or-later
#include "filesystem/File.h"
#include "platform/posix/filesystem/PosixFile.h"
#include "ServiceBroker.h"
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <whb/sdcard.h>
#include <array>
#include <cstring>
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
bool fail(const char* stage){OSReport("KODI_LOCAL_CFILE_WRITE_FAIL stage=%s errno=%d\n",stage,errno);return false;}
bool absent(const std::string& p){struct stat s{};errno=0;return stat(p.c_str(),&s)==-1 && errno==ENOENT;}
bool gate(){
  if(mkdir(root,0700)!=0)return fail("exclusive_directory");
  const auto path=std::string(root)+"/profiles.xml",renamed=std::string(root)+"/saved.xml",large=std::string(root)+"/large",nested=std::string(root)+"/nested";
  const CURL a=local(path),b=local(renamed);
  bool ok=true,own_nested=false;
  CFile file;
  do {
#define CHECK(x,s) if(!(x)){ok=fail(s);break;}
    CHECK(mkdir(nested.c_str(),0700)==0,"nested_create");own_nested=true;
    const int lf=open(large.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);
    CHECK(lf>=0,"large_create");
    // Actual 1 MiB+1 write, no dependency on sparse or cached ftruncate.
    std::array<uint8_t,4096> zeros{}; bool large_ok=true;
    for(unsigned i=0;i<256;i++)if(write(lf,zeros.data(),zeros.size())!=ssize_t(zeros.size())){large_ok=false;break;}
    if(large_ok)large_ok=write(lf,zeros.data(),1)==1;
    const bool large_closed=close(lf)==0;CHECK(large_ok&&large_closed,"large_bytes");
    CHECK(!CFile::Exists(a)&&!CFile::Exists(path,false),"initial_absent");
    CHECK(!file.OpenForWrite(local(nested),true)&&!file.GetImplementation()&&errno==EFBIG,"directory_reject");
    CHECK(!file.OpenForWrite(local(large),true)&&!file.GetImplementation()&&errno==EFBIG,"oversize_reject");
    struct stat st{};CHECK(stat(large.c_str(),&st)==0&&st.st_size==1024*1024+1,"oversize_intact");
    unsigned rejected=0;
    for(const char* proto:{"smb","http","https","zip","plugin","special","filex"}){
      CURL bad=a;bad.SetProtocol(proto);
      if(!file.OpenForWrite(bad,true)&&!CFile::Exists(bad)&&!CFile::Delete(bad)&&!CFile::Rename(a,bad))++rejected;else file.Close();
    }
    CURL bad=a;bad.SetHostName("synthetic.invalid");
    if(!file.OpenForWrite(bad,true)&&!CFile::Exists(bad)&&!CFile::Delete(bad))++rejected;else file.Close();
    bad=local(std::string(root)+"/../outside");
    if(!file.OpenForWrite(bad,true)&&!CFile::Exists(bad)&&!CFile::Delete(bad))++rejected;else file.Close();
    if(!file.OpenForWrite("special://masterprofile/profiles.xml",true)&&!CFile::Exists("special://masterprofile/profiles.xml")&&!CFile::Delete("special://masterprofile/profiles.xml"))++rejected;else file.Close();
    CHECK(rejected==10,"urls");
    static const char xml[]="<profiles><profile><name>fixture</name></profile></profiles>";
    constexpr size_t n=sizeof(xml)-1;
    CHECK(file.OpenForWrite(path,true)&&dynamic_cast<CPosixFile*>(file.GetImplementation()),"original_open_write");
    CHECK(!file.OpenForWrite(b,true)&&errno==EBUSY&&file.GetImplementation(),"already_open");
    CHECK(file.Write(nullptr,1)==-1&&file.Write(nullptr,0)==0,"null_zero");
    CHECK(file.Write(xml,n)==ssize_t(n)&&file.GetPosition()==int64_t(n)&&file.GetLength()==int64_t(n),"write");
    file.Flush();
    CHECK(CFile::Exists(path)&&CFile::Exists(a,false),"exists");
    CHECK(file.Seek(0)==0,"seek");
    std::array<char,sizeof(xml)> rd{};
    CHECK(file.Read(rd.data(),rd.size())==ssize_t(n)&&std::memcmp(rd.data(),xml,n)==0,"readback");
    CHECK(file.Seek(3)==3,"bound_anchor");
    char byte='x';CHECK(file.Write(&byte,std::numeric_limits<size_t>::max())==-1&&errno==EFBIG&&file.GetPosition()==3,"size_max");
    // Do not assume a native seek beyond EOF extends or succeeds. The cap
    // check is also directly covered by a count too big at a valid position.
    CHECK(file.Write(&byte,1024*1024)==-1&&errno==EFBIG&&file.GetLength()==int64_t(n)&&file.GetPosition()==3,"size_cap");
    file.Close();
    CHECK(file.OpenForWrite(a,false)&&file.Write("AB",2)==2&&file.GetLength()==int64_t(n),"preserve_open_write");
    file.Close();
    CHECK(file.Open(path)&&file.Read(rd.data(),rd.size())==ssize_t(n)&&rd[0]=='A'&&rd[1]=='B'&&std::memcmp(rd.data()+2,xml+2,n-2)==0,"preserve_read");
    file.Close();
    CHECK(file.OpenForWrite(path,true)&&file.GetLength()==0&&file.Write(xml,n)==ssize_t(n),"overwrite");
    file.Flush();file.Close();
    OSReport("KODI_LOCAL_CFILE_WRITE_IO xml_bytes=60 rejects=10 no_cache=1 preserve=1 overwrite=1 bounds=2 oversize_intact=1\n");
    CHECK(CFile::Rename(path,renamed)&&!CFile::Exists(path)&&CFile::Exists(b),"rename");
    std::vector<uint8_t> v;
    CHECK(file.LoadFile(renamed,v)==ssize_t(n)&&std::memcmp(v.data(),xml,n)==0,"load");
    file.Close();
    CHECK(CFile::Delete(renamed)&&!CFile::Exists(b)&&!CFile::Delete(b),"delete");
    OSReport("KODI_LOCAL_CFILE_WRITE_LOAD load_bytes=60 rename=1 delete=1 literal_adapters=1\n");
#undef CHECK
  }while(false);
  file.Close();
  for(const auto& p:{path,renamed,large})if(!absent(p)&&(unlink(p.c_str())!=0||!absent(p)))ok=fail("cleanup_file");
  if(own_nested&&(rmdir(nested.c_str())!=0||!absent(nested)))ok=fail("cleanup_nested");
  if(rmdir(root)!=0||!absent(root))ok=fail("cleanup_dir");
  if(ok)OSReport("KODI_LOCAL_CFILE_WRITE_CLEANUP files=0 dirs=0\n");
  return ok;
}
}
int main(){
  WHBProcInit();CServiceBroker::CreateLogging();bool ok=CServiceBroker::IsLoggingUp();
  if(ok&&WHBMountSdCard()){
    const char* path=WHBGetSdCardMountPath();
    if(path&&std::strcmp(path,"/vol/external01")==0){OSReport("KODI_LOCAL_CFILE_WRITE_MOUNT actual=1\n");ok=gate();}
    else ok=fail("mount_path");
    const bool unmount=WHBUnmountSdCard();OSReport("KODI_LOCAL_CFILE_WRITE_UNMOUNT actual=%u\n",unsigned(unmount));ok=ok&&unmount;
  }else ok=fail("mount_or_logging");
  CServiceBroker::DestroyLogging();ok=ok&&!CServiceBroker::IsLoggingUp();
  OSReport("KODI_LOCAL_CFILE_WRITE_%s rc=%d logging_destroyed=%u\n",ok?"PASS":"FAIL",ok?0:1,unsigned(!CServiceBroker::IsLoggingUp()));
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();return ok?0:1;
}
