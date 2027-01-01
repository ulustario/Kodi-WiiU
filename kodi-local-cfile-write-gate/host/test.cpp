// SPDX-License-Identifier: GPL-2.0-or-later
#include "filesystem/File.h"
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
 std::string root(dir),path=root+"/profiles.xml",renamed=root+"/saved.xml",large=root+"/large",nested=root+"/nested";
 assert(mkdir(nested.c_str(),0700)==0);
 int lf=open(large.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);assert(lf>=0&&ftruncate(lf,1024*1024+1)==0&&close(lf)==0);
 const CURL a=local(path),b=local(renamed);
 CFile file;
 assert(!CFile::Exists(a)&&!CFile::Exists(path,false));
 assert(!file.OpenForWrite(local(nested),true)&&!file.GetImplementation()&&errno==EFBIG);
 assert(!file.OpenForWrite(local(large),true)&&!file.GetImplementation()&&errno==EFBIG);
 struct stat st{};assert(stat(large.c_str(),&st)==0&&st.st_size==1024*1024+1);
 unsigned rejects=0;
 for(const char* proto:{"smb","http","https","zip","plugin","special","filex"}){
   CURL bad=a;bad.SetProtocol(proto);assert(!file.OpenForWrite(bad,true)&&!CFile::Exists(bad)&&!CFile::Delete(bad)&&!CFile::Rename(a,bad));++rejects;
 }
 CURL bad=a;bad.SetHostName("synthetic.invalid");assert(!file.OpenForWrite(bad,true)&&!CFile::Exists(bad)&&!CFile::Delete(bad));++rejects;
 bad=local(root+"/../outside");assert(!file.OpenForWrite(bad,true)&&!CFile::Exists(bad)&&!CFile::Delete(bad));++rejects;
 assert(!file.OpenForWrite("special://masterprofile/profiles.xml",true)&&!CFile::Exists("special://masterprofile/profiles.xml")&&!CFile::Delete("special://masterprofile/profiles.xml"));++rejects;
 static const char xml[]="<profiles><profile><name>fixture</name></profile></profiles>";
 const size_t n=sizeof(xml)-1;
 assert(file.OpenForWrite(path,true)&&dynamic_cast<CPosixFile*>(file.GetImplementation()));
 assert(!file.OpenForWrite(b,true)&&errno==EBUSY&&file.GetImplementation());
 assert(file.Write(nullptr,1)==-1&&file.Write(nullptr,0)==0);
 assert(file.Write(xml,n)==ssize_t(n)&&file.GetPosition()==int64_t(n)&&file.GetLength()==int64_t(n));file.Flush();
 assert(CFile::Exists(path)&&CFile::Exists(a,false));
 assert(file.Seek(0)==0);std::array<char,sizeof(xml)> rd{};assert(file.Read(rd.data(),rd.size())==ssize_t(n)&&std::memcmp(rd.data(),xml,n)==0);
 assert(file.Seek(3)==3);char byte='x';assert(file.Write(&byte,std::numeric_limits<size_t>::max())==-1&&errno==EFBIG&&file.GetPosition()==3);
 assert(file.Seek(1024*1024)==1024*1024&&file.Write(&byte,1)==-1&&errno==EFBIG&&file.GetLength()==int64_t(n));
 file.Close();
 assert(file.OpenForWrite(a,false)&&file.Write("AB",2)==2&&file.GetLength()==int64_t(n));file.Close();
 assert(file.Open(path)&&file.Read(rd.data(),rd.size())==ssize_t(n)&&rd[0]=='A'&&rd[1]=='B'&&std::memcmp(rd.data()+2,xml+2,n-2)==0);
 file.Close();
 assert(file.OpenForWrite(path,true)&&file.GetLength()==0&&file.Write(xml,n)==ssize_t(n));file.Flush();file.Close();
 assert(CFile::Rename(path,renamed)&&!CFile::Exists(path)&&CFile::Exists(b));
 std::vector<uint8_t> v;assert(file.LoadFile(renamed,v)==ssize_t(n)&&std::memcmp(v.data(),xml,n)==0);file.Close();
 assert(CFile::Delete(renamed)&&!CFile::Exists(b)&&!CFile::Delete(b));
 assert(unlink(large.c_str())==0&&rmdir(nested.c_str())==0&&rmdir(dir)==0);
 CServiceBroker::DestroyLogging();assert(!CServiceBroker::IsLoggingUp());
 std::printf("KODI_LOCAL_CFILE_WRITE_HOST_PASS xml_bytes=%zu rejects=%u no_cache=1 preserve=1 overwrite=1 bounds=2 oversize_intact=1 rename=1 delete=1 literal_adapters=1 cleanup=1\n",n,rejects);
}
