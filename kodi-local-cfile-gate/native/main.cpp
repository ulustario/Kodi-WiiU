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
bool fail(const char* stage){OSReport("KODI_LOCAL_CFILE_FAIL stage=%s errno=%d\n",stage,errno);return false;}
bool absent(const std::string& p){struct stat s{};errno=0;return stat(p.c_str(),&s)==-1 && errno==ENOENT;}
bool gate(){
  if(mkdir(root,0700)!=0)return fail("exclusive_directory");
  const auto path=std::string(root)+"/fixture.mp4",empty=std::string(root)+"/empty",large=std::string(root)+"/large";
  bool ok=true;
  CFile file;
  std::array<uint8_t,137> bytes{},out{};for(size_t i=0;i<bytes.size();i++)bytes[i]=uint8_t(i*53+7);
  do {
#define CHECK(x,s) if(!(x)){ok=fail(s);break;}
    const int fd=open(path.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);
    CHECK(fd>=0,"fixture_create");
    const bool wrote=write(fd,bytes.data(),bytes.size())==ssize_t(bytes.size());
    const bool closed=close(fd)==0;CHECK(wrote&&closed,"fixture_write");
    const int ef=open(empty.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);
    CHECK(ef>=0,"empty_create");CHECK(close(ef)==0,"empty_close");
    const int lf=open(large.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);
    CHECK(lf>=0,"large_create");
    // Write real bytes, no sparse seek/ftruncate semantics required.
    std::array<uint8_t,4096> zeros{}; bool large_ok=true;
    for(unsigned i=0;i<256;i++)if(write(lf,zeros.data(),zeros.size())!=ssize_t(zeros.size())){large_ok=false;break;}
    if(large_ok)large_ok=write(lf,zeros.data(),1)==1;
    const bool large_closed=close(lf)==0;CHECK(large_ok&&large_closed,"large_bytes");
    const CURL a=local(path);
    CHECK(file.GetImplementation()==nullptr&&file.Read(out.data(),1)==-1&&file.Seek(0)==-1&&file.GetLength()==0&&file.GetPosition()==-1,"closed");
    struct __stat64 st{};CHECK(file.Stat(&st)==-1&&errno==ENOENT,"closed_stat");
    CHECK(!file.Open(local(std::string(root)+"/missing"))&&file.GetImplementation()==nullptr,"missing");
    CHECK(!file.Open(local(large))&&file.GetImplementation()==nullptr&&errno==EFBIG,"large_reject");
    unsigned rejected=0;
    for(unsigned flag:{READ_CACHED,READ_CHUNKED,READ_BITRATE,READ_MULTI_STREAM,READ_AUDIO_VIDEO,READ_AFTER_WRITE,READ_REOPEN,0x80000000u}){
      if(!file.Open(a,flag)&&file.GetImplementation()==nullptr&&errno==ENOTSUP)++rejected;
      else file.Close();
    }
    CHECK(rejected==8,"flags");
    for(const char* proto:{"smb","http","https","zip","plugin","special","filex"}){
      CURL bad=a;bad.SetProtocol(proto);if(!file.Open(bad)&&file.GetImplementation()==nullptr)++rejected;else file.Close();
    }
    CURL bad=a;bad.SetHostName("synthetic.invalid");if(!file.Open(bad))++rejected;else file.Close();
    bad=local(std::string(root)+"/../outside");if(!file.Open(bad))++rejected;else file.Close();
    CHECK(rejected==17,"urls");
    CHECK(file.Open(a,READ_NO_BUFFER|READ_NO_CACHE)&&dynamic_cast<CPosixFile*>(file.GetImplementation()),"original_open");
    CHECK(!file.Open(a)&&file.GetImplementation()!=nullptr,"already_open");
    CHECK(file.GetLength()==137&&file.GetPosition()==0&&file.Stat(&st)==0&&st.st_size==137&&st.st_blocks==1&&S_ISREG(st.st_mode),"stat");
    CHECK(file.Read(nullptr,1)==-1&&file.Read(nullptr,0)==0&&file.GetPosition()==0,"null_zero");
    CHECK(file.Read(out.data(),32)==32&&std::memcmp(out.data(),bytes.data(),32)==0&&file.GetPosition()==32,"read32");
    CHECK(file.Seek(-7,SEEK_CUR)==25&&file.Read(out.data(),13)==13&&std::memcmp(out.data(),bytes.data()+25,13)==0,"seek_cur");
    CHECK(file.Seek(-5,SEEK_END)==132&&file.Read(out.data(),out.size())==5&&std::memcmp(out.data(),bytes.data()+132,5)==0,"seek_end");
    CHECK(file.Read(out.data(),1)==0&&file.GetPosition()==137,"eof");
    CHECK(file.Seek(11)==11,"anchor");
    CHECK(file.Seek(-12,SEEK_CUR)==-1&&file.GetPosition()==11,"neg");
    CHECK(file.Seek(std::numeric_limits<int64_t>::min(),SEEK_CUR)==-1&&file.GetPosition()==11,"min64");
    CHECK(file.Seek(0x100000000LL)==-1&&file.GetPosition()==11,"over32");
    CHECK(file.Seek(-138,SEEK_END)==-1&&file.GetPosition()==11,"negative_end");
    uint8_t one=0;CHECK(file.Read(&one,1)==1&&one==bytes[11]&&file.GetPosition()==12,"actual_cursor");
    CHECK(file.IoControl(IOCTRL_SEEK_POSSIBLE,nullptr)==1&&file.GetChunkSize()==0,"io_control");
    CHECK(file.Truncate(1)==-1&&errno==ENOTSUP,"truncate_unsupported");
    OSReport("KODI_LOCAL_CFILE_READ bytes=137 flags_reject=8 urls_reject=9 bounds=4 byte=1 eof=1 blocks=1\n");
    file.Close();file.Close();CHECK(file.GetImplementation()==nullptr&&file.GetPosition()==-1,"close");
    CHECK(file.Open(a,READ_TRUNCATED)&&file.Read(out.data(),out.size())==137&&out==bytes&&file.Read(out.data(),1)==0,"read_truncated");
    file.Close();
    std::vector<uint8_t> v;
    CHECK(file.LoadFile(a,v)==137&&v==std::vector<uint8_t>(bytes.begin(),bytes.end()),"load_file");
    file.Close();CHECK(file.LoadFile(local(empty),v)==0&&v.empty(),"load_empty");
    file.Close();CHECK(file.LoadFile(local(std::string(root)+"/missing"),v)==0&&v.empty()&&file.GetImplementation()==nullptr,"load_missing");
    OSReport("KODI_LOCAL_CFILE_LOAD truncated=1 load=137 load_empty=0 missing_recover=1 oversize_reject=1\n");
#undef CHECK
  }while(false);
  file.Close();
  for(const auto& p:{path,empty,large})if(!absent(p)&&(unlink(p.c_str())!=0||!absent(p)))ok=fail("cleanup_file");
  if(rmdir(root)!=0||!absent(root))ok=fail("cleanup_dir");
  if(ok)OSReport("KODI_LOCAL_CFILE_CLEANUP files=0 dirs=0\n");
  return ok;
}
}
int main(){
  WHBProcInit();CServiceBroker::CreateLogging();bool ok=CServiceBroker::IsLoggingUp();
  if(ok&&WHBMountSdCard()){
    const char* path=WHBGetSdCardMountPath();
    if(path&&std::strcmp(path,"/vol/external01")==0){OSReport("KODI_LOCAL_CFILE_MOUNT actual=1\n");ok=gate();}
    else ok=fail("mount_path");
    const bool unmount=WHBUnmountSdCard();OSReport("KODI_LOCAL_CFILE_UNMOUNT actual=%u\n",unsigned(unmount));ok=ok&&unmount;
  }else ok=fail("mount_or_logging");
  CServiceBroker::DestroyLogging();ok=ok&&!CServiceBroker::IsLoggingUp();
  OSReport("KODI_LOCAL_CFILE_%s rc=%d logging_destroyed=%u\n",ok?"PASS":"FAIL",ok?0:1,unsigned(!CServiceBroker::IsLoggingUp()));
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();return ok?0:1;
}
