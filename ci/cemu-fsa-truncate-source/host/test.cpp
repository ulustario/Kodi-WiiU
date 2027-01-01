#include "Common/unix/FileStream_unix.h"
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <array>
#include <limits>
#include <cassert>
// Real FileStream implementation below is compiled unchanged from patched source.
// Minimal host adapter type only to run the exact extracted fsc method bodies.
enum class LogType {Force};
template<typename... T> void cemuLog_log(LogType,const char*,T...) {}
constexpr int FSC_TYPE_FILE=1;
constexpr int FSC_TYPE_DIRECTORY=2;
class FSCVirtualFile {
public:
 virtual ~FSCVirtualFile()=default;
 virtual bool fscSetFileLength(uint64)=0;
 int m_type=FSC_TYPE_FILE;
 bool m_isWritable=true;
};
class FSCVirtualFile_Host: public FSCVirtualFile {
public:
 FileStream* m_fs{};
 uint64 m_seek{},m_fileSize{};
 bool fscSetFileLength(uint64 endOffset) override;
 uint32 fscReadData(void*, uint32);
};
bool fsc_isFile(FSCVirtualFile*f){return f->m_type==FSC_TYPE_FILE;}
bool fsc_isWritable(FSCVirtualFile*f){return f->m_isWritable;}
enum class FSCTruncateResult {Ok,NotFile,ReadOnly,Failed};
static int lockDepth=0;
#define fscEnter() assert(lockDepth++==0)
#define fscLeave() assert(--lockDepth==0)
#define cemu_assert_suspicious() assert(false)
#include "host_methods.inc"
static uint64 size(const char* p){struct stat s{};assert(!stat(p,&s));return s.st_size;}
int main() {
 char path[]="/tmp/kodi-fsa-owned-src-XXXXXX";
 int fd=mkstemp(path);assert(fd>=0);assert(!close(fd));
 auto *p=FileStream::createFile2(path);assert(p);
 std::array<char,64> bytes{};for(unsigned i=0;i<64;i++) bytes[i]=char(i+7);
 assert(p->writeData(bytes.data(),64)==64);
 FSCVirtualFile_Host v;v.m_fs=p;v.m_seek=31;v.m_fileSize=64;
 // exact stack uses fsc_setFileLength then host adapter then actual FileStream.
 assert(fsc_setFileLength(&v,31)==FSCTruncateResult::Ok && v.m_seek==31 && v.m_fileSize==31 && size(path)==31);
 p->SetPosition(0);std::array<char,31> shortbuf{};assert(p->readData(shortbuf.data(),31)==31&&!memcmp(shortbuf.data(),bytes.data(),31));
 v.m_seek=31;assert(fsc_setFileLength(&v,48)==FSCTruncateResult::Ok && v.m_seek==31&&v.m_fileSize==48&&size(path)==48);
 std::array<char,17> tail{};tail.fill(1);assert(p->readData(tail.data(),17)==17);for(char c:tail)assert(c==0);
 v.m_seek=48;assert(fsc_setFileLength(&v,0)==FSCTruncateResult::Ok&&v.m_seek==48&&v.m_fileSize==0&&size(path)==0);
 // Exact host read returns real EOF and doesn't poison stream when cursor is past new end.
 char eof=1;assert(v.fscReadData(&eof,1)==0&&eof==1&&v.m_seek==48);
 // Ensure actual stream restored cursor48: write extends to49, sparse gap is zero.
 char marker='Z';assert(p->writeData(&marker,1)==1);delete p;assert(size(path)==49);
 int rd=open(path,O_RDONLY);assert(rd>=0);std::array<char,49> gap{};assert(read(rd,gap.data(),49)==49);for(unsigned i=0;i<48;i++)assert(gap[i]==0);assert(gap[48]=='Z');close(rd);
 p=FileStream::openFile2(path,false);assert(p);v.m_fs=p;v.m_isWritable=false;v.m_fileSize=49;v.m_seek=0;
 assert(fsc_setFileLength(&v,12)==FSCTruncateResult::ReadOnly&&size(path)==49&&v.m_fileSize==49&&v.m_seek==0);
 // Underlying actual readonly stream failure even if virtual caller says writable.
 v.m_isWritable=true;assert(fsc_setFileLength(&v,12)==FSCTruncateResult::Failed&&size(path)==49&&v.m_fileSize==49&&v.m_seek==0);
 char c=1;assert(p->readData(&c,1)==1&&c==0);delete p;
 v.m_type=FSC_TYPE_DIRECTORY;assert(fsc_setFileLength(&v,0)==FSCTruncateResult::NotFile);
 v.m_type=FSC_TYPE_FILE;
 p=FileStream::openFile2(path,true);assert(p);v.m_fs=p;v.m_fileSize=49;v.m_seek=10;
 // Reopen same pathname with different inode: mutate only original descriptor.
 assert(!unlink(path));int replacement=open(path,O_RDWR|O_CREAT|O_EXCL,0600);assert(replacement>=0);assert(write(replacement,"new",3)==3);
 assert(fsc_setFileLength(&v,12)==FSCTruncateResult::Ok&&v.m_fileSize==12&&v.m_seek==10&&size(path)==3);
 assert(p->GetSize()==12);delete p;close(replacement);assert(!unlink(path));
 puts("CEMU_FSA_TRUNCATE_SOURCE_HOST PASS exact_filestream=1 exact_host_methods=3 shrink=31 extend=48 zero=1 cursor=1 eof=1 readonly=1 failed=1 notfile=1 identity=1");
}
