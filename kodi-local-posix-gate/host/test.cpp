#include "filesystem/FileFactory.h"
#include "platform/posix/filesystem/PosixFile.h"
#include "URL.h"
#include "ServiceBroker.h"
#include <cassert>
#include <array>
#include <cstring>
#include <memory>
#include <limits>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <cstdio>
using namespace XFILE;
static CURL local(const std::string& p){CURL u;u.SetFileName(p);return u;}
int main() {
 CServiceBroker::CreateLogging(); assert(CServiceBroker::IsLoggingUp());
 char dir[]="/tmp/kodi-posix-host-XXXXXX";assert(mkdtemp(dir));
 std::string root(dir);CURL a=local(root+"/data.MP4"), b=local(root+"/done.MP4"), dr=local(root);
 assert(a.GetFileType()=="mp4");
 for(const char* proto:{"smb","http","https","zip","plugin","special","filex"}){CURL bad=a;bad.SetProtocol(proto);assert(CFileFactory::CreateLoader(bad)==nullptr);}
 CURL bad=a;bad.SetHostName("synthetic.invalid");assert(!CFileFactory::CreateLoader(bad));
 bad=local(root+"/../outside");assert(!CFileFactory::CreateLoader(bad));
 std::unique_ptr<IFile> f(CFileFactory::CreateLoader(a)); assert(dynamic_cast<CPosixFile*>(f.get()));assert(!f->Exists(a));
 assert(!f->Open(bad));
 assert(f->OpenForWrite(a,false));std::array<uint8_t,64> bytes{},out{};for(unsigned i=0;i<64;i++) bytes[i]=uint8_t(i*53+7);
 assert(f->Write(bytes.data(),bytes.size())==64);f->Flush();
 assert(f->GetLength()==64&&f->GetPosition()==64);assert(f->Seek(0)==0&&f->Read(out.data(),out.size())==64&&out==bytes);
 assert(f->Read(out.data(),1)==0);assert(f->Seek(11)==11);
 assert(f->Seek(-12,SEEK_CUR)==-1&&f->GetPosition()==11);
 assert(f->Seek(std::numeric_limits<int64_t>::min(),SEEK_CUR)==-1&&f->GetPosition()==11);
 assert(f->Seek(0x100000000LL)==-1&&f->GetPosition()==11);
 assert(f->Seek(-65,SEEK_END)==-1&&f->GetPosition()==11);
 assert(f->Truncate(31)==-1&&errno==ENOTSUP&&f->GetLength()==64&&f->GetPosition()==11);
 struct __stat64 st{};assert(!f->Stat(&st)&&st.st_size==64&&S_ISREG(st.st_mode));assert(!f->Stat(a,&st)&&st.st_size==64&&S_ISREG(st.st_mode));
 f->Close();assert(f->Exists(a));assert(f->Rename(a,b));assert(!f->Exists(a)&&f->Exists(b));
 assert(f->Open(b));assert(f->Read(out.data(),64)==64&&out==bytes);assert(f->Write(bytes.data(),1)<0);
 f->Close();assert(f->Delete(b)&&!f->Exists(b));assert(!f->Stat(dr,&st)&&S_ISDIR(st.st_mode)&&!f->Exists(dr));
 f.reset();assert(!rmdir(dir));
 CServiceBroker::DestroyLogging();assert(!CServiceBroker::IsLoggingUp());
 puts("KODI_LOCAL_POSIX_FACTORY_HOST PASS factory=original_local posix=original io=64 eof=1 stat=1 rename=1 delete=1 bounds=4 negatives=9 truncate_unsupported=1 direct_reject=1 logging=1");
}
