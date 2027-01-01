// SPDX-License-Identifier: GPL-2.0-or-later
#include "filesystem/File.h"
#include "filesystem/FileFactory.h"
#include "platform/posix/filesystem/PosixFile.h"
#include "ServiceBroker.h"
#include <cassert>
#include <array>
#include <cstring>
#include <limits>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <cstdio>
using namespace XFILE;
static CURL local(const std::string& p){CURL u;u.SetFileName(p);return u;}
int main(){
 CServiceBroker::CreateLogging();assert(CServiceBroker::IsLoggingUp());
 char dir[]="/tmp/kodi-posix-host-XXXXXX";assert(mkdtemp(dir));
 const std::string root(dir),path=root+"/fixture.mp4",empty=root+"/empty",large=root+"/large";
 std::array<uint8_t,137> bytes{},out{};for(size_t i=0;i<bytes.size();i++)bytes[i]=uint8_t(i*53+7);
 const int fd=open(path.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);assert(fd>=0&&write(fd,bytes.data(),bytes.size())==ssize_t(bytes.size())&&close(fd)==0);
 const int ef=open(empty.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);assert(ef>=0&&close(ef)==0);
 const int lf=open(large.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);assert(lf>=0&&ftruncate(lf,1024*1024+1)==0&&close(lf)==0);
 const CURL a=local(path);
 CFile file;
 assert(file.GetImplementation()==nullptr&&file.Read(out.data(),1)==-1&&file.Seek(0)==-1&&file.GetLength()==0&&file.GetPosition()==-1);
 struct __stat64 st{};assert(file.Stat(&st)==-1&&errno==ENOENT);
 assert(!file.Open(local(root+"/missing"))&&file.GetImplementation()==nullptr);
 assert(!file.Open(local(large))&&file.GetImplementation()==nullptr&&errno==EFBIG);
 unsigned rejections=0;
 for(unsigned flag:{READ_CACHED,READ_CHUNKED,READ_BITRATE,READ_MULTI_STREAM,READ_AUDIO_VIDEO,READ_AFTER_WRITE,READ_REOPEN,0x80000000u}){
   assert(!file.Open(a,flag)&&file.GetImplementation()==nullptr&&errno==ENOTSUP);++rejections;
 }
 for(const char* proto:{"smb","http","https","zip","plugin","special","filex"}){CURL bad=a;bad.SetProtocol(proto);assert(!file.Open(bad)&&file.GetImplementation()==nullptr);++rejections;}
 CURL bad=a;bad.SetHostName("synthetic.invalid");assert(!file.Open(bad));++rejections;
 bad=local(root+"/../outside");assert(!file.Open(bad));++rejections;
 assert(file.Open(a,READ_NO_BUFFER|READ_NO_CACHE)&&dynamic_cast<CPosixFile*>(file.GetImplementation()));
 assert(!file.Open(a)&&file.GetImplementation()!=nullptr);
 assert(file.GetLength()==137&&file.GetPosition()==0&&file.Stat(&st)==0&&st.st_size==137&&S_ISREG(st.st_mode));
 assert(file.Read(nullptr,1)==-1&&file.Read(nullptr,0)==0&&file.GetPosition()==0);
 assert(file.Read(out.data(),32)==32&&std::memcmp(out.data(),bytes.data(),32)==0&&file.GetPosition()==32);
 assert(file.Seek(-7,SEEK_CUR)==25&&file.Read(out.data(),13)==13&&std::memcmp(out.data(),bytes.data()+25,13)==0);
 assert(file.Seek(-5,SEEK_END)==132&&file.Read(out.data(),out.size())==5&&std::memcmp(out.data(),bytes.data()+132,5)==0);
 assert(file.Read(out.data(),1)==0&&file.GetPosition()==137);
 assert(file.Seek(11)==11);
 assert(file.Seek(-12,SEEK_CUR)==-1&&file.GetPosition()==11);
 assert(file.Seek(std::numeric_limits<int64_t>::min(),SEEK_CUR)==-1&&file.GetPosition()==11);
 assert(file.Seek(0x100000000LL)==-1&&file.GetPosition()==11);
 assert(file.Seek(-138,SEEK_END)==-1&&file.GetPosition()==11);
 uint8_t one=0;assert(file.Read(&one,1)==1&&one==bytes[11]&&file.GetPosition()==12);
 assert(file.IoControl(IOCTRL_SEEK_POSSIBLE,nullptr)==1&&file.GetChunkSize()==0);
 assert(file.Truncate(1)==-1&&errno==ENOTSUP);
 file.Close();file.Close();assert(file.GetImplementation()==nullptr&&file.GetPosition()==-1);
 assert(file.Open(a,READ_TRUNCATED)&&file.Read(out.data(),out.size())==137&&out==bytes&&file.Read(out.data(),1)==0);
 file.Close();
 std::vector<uint8_t> v;
 assert(file.LoadFile(a,v)==137&&v==std::vector<uint8_t>(bytes.begin(),bytes.end()));
 file.Close();assert(file.LoadFile(local(empty),v)==0&&v.empty());
 file.Close();assert(file.LoadFile(local(root+"/missing"),v)==0&&v.empty()&&file.GetImplementation()==nullptr);
 assert(unlink(path.c_str())==0&&unlink(empty.c_str())==0&&unlink(large.c_str())==0&&rmdir(dir)==0);
 CServiceBroker::DestroyLogging();assert(!CServiceBroker::IsLoggingUp());
 std::printf("KODI_LOCAL_CFILE_HOST_PASS read=137 flags_reject=8 urls_reject=9 total_reject=%u bounds=4 byte=1 eof=1 truncated=1 load=137 load_empty=0 missing_recover=1 oversize_reject=1 cleanup=1\n",rejections);
}
