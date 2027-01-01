// SPDX-License-Identifier: GPL-2.0-or-later
// Separate actual WUT VFS boundary diagnostic, no large file writes or truncate.
#include <sys/types.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <dirent.h>
#include <cerrno>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <limits>
#include <string>
#ifdef __WIIU__
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <whb/sdcard.h>
#define LOG(...) OSReport(__VA_ARGS__)
#else
#define LOG(...) std::printf(__VA_ARGS__)
#endif
static_assert(sizeof(off_t)==8 && std::numeric_limits<off_t>::is_signed,"real signed64 offsets");
namespace {
constexpr const char* PREFIX="KODI_WIIU_VFS_BOUNDARY";
bool fail(const char* stage)
{
    LOG("%s_FAIL stage=%s errno=%d\n",PREFIX,stage,errno);return false;
}
bool absent(const std::string& path)
{
    struct stat s{};errno=0;return stat(path.c_str(),&s)==-1 && errno==ENOENT;
}
void stat_report(const char* stage,const struct stat& st)
{
    LOG("%s_STAT stage=%s regular=%u directory=%u size=%lld blksize=%lld blocks=%lld\n",PREFIX,stage,
        static_cast<unsigned>(S_ISREG(st.st_mode)!=0),static_cast<unsigned>(S_ISDIR(st.st_mode)!=0),
        static_cast<long long>(st.st_size),static_cast<long long>(st.st_blksize),static_cast<long long>(st.st_blocks));
}
bool check_regular(const struct stat& st,off_t size)
{
    return S_ISREG(st.st_mode)&&st.st_size==size&&st.st_blksize>0&&st.st_blocks>=0;
}
bool invalid_seek(int fd,const char* stage,off_t amount,int whence)
{
    if(lseek(fd,123,SEEK_SET)!=123)return fail("seek_anchor");
    errno=0;LOG("%s_BEFORE stage=%s\n",PREFIX,stage);
    const off_t result=lseek(fd,amount,whence);const int err=errno;
    const off_t after=lseek(fd,0,SEEK_CUR);
    LOG("%s_SEEK stage=%s result=%lld errno=%d after=%lld\n",PREFIX,stage,static_cast<long long>(result),err,static_cast<long long>(after));
    return result==-1&&err>0&&after==123;
}
bool sample_gate(const std::string& root)
{
    const std::string path=root+"/sample.mp4";struct stat st{};
    LOG("%s_BEFORE stage=sample_stat\n",PREFIX);
    if(stat(path.c_str(),&st)!=0||!check_regular(st,10061))return fail("sample_stat");
    stat_report("sample_stat",st);
    // POSIX st_blocks is allocated 512-byte blocks, not merely file size.
    // Report the observed number, not an assumed disk allocation.
    const int fd=open(path.c_str(),O_RDONLY);if(fd<0)return fail("sample_open");
    bool ok=true;
    do {
        LOG("%s_BEFORE stage=sample_fstat\n",PREFIX);
        if(fstat(fd,&st)!=0||!check_regular(st,10061)){ok=fail("sample_fstat");break;}
        stat_report("sample_fstat",st);
        const auto min=std::numeric_limits<off_t>::min();
        if(!invalid_seek(fd,"min_set",min,SEEK_SET))ok=fail("min_set");
        if(!invalid_seek(fd,"min_cur",min,SEEK_CUR))ok=fail("min_cur");
        if(!invalid_seek(fd,"min_end",min,SEEK_END))ok=fail("min_end");
        if(lseek(fd,123,SEEK_SET)!=123){ok=fail("large_anchor");break;}
        LOG("%s_BEFORE stage=over_u32\n",PREFIX);errno=0;
        constexpr off_t big=static_cast<off_t>(UINT64_C(0x100000000));
        const off_t result=lseek(fd,big,SEEK_SET);const int err=errno;
        const off_t pos=lseek(fd,0,SEEK_CUR);
#ifdef __WIIU__
        // Pinned WUT FSA specifically rejects offsets above UINT32_MAX.
        const bool good=result==-1&&err>0&&pos==123;
#else
        // Host filesystems can legitimately seek this far in read-only mode.
        std::uint8_t byte=0;
        const bool good=(result==-1&&err>0&&pos==123)||(result==big&&pos==big&&read(fd,&byte,1)==0);
#endif
        LOG("%s_SEEK stage=over_u32 result=%lld errno=%d after=%lld\n",PREFIX,static_cast<long long>(result),err,static_cast<long long>(pos));
        if(!good)ok=fail("over_u32");
        if(lseek(fd,0,SEEK_SET)!=0)ok=fail("restore");
    }while(false);
    if(close(fd)!=0)ok=fail("sample_close");
    return ok;
}
bool owned_gate(const std::string& root)
{
    const std::string dir=root+"/wiiu-vfs-boundary.dir",part=dir+"/empty.part",done=dir+"/data.done";
    if(mkdir(dir.c_str(),0700)!=0)return fail("mkdir_exclusive");
    int fd=-1,dirfd=-1;bool own_part=false,own_done=false,ok=true;
    do {
        struct stat st{};
        LOG("%s_BEFORE stage=directory_stat\n",PREFIX);
        if(stat(dir.c_str(),&st)!=0||!S_ISDIR(st.st_mode)||st.st_blksize<=0){ok=fail("directory_stat");break;}
        stat_report("directory_stat",st);
        LOG("%s_BEFORE stage=directory_open\n",PREFIX);errno=0;
        dirfd=open(dir.c_str(),O_RDONLY);const int direrror=errno;
        if(dirfd<0){LOG("%s_DIRECTORY_FD supported=0 errno=%d\n",PREFIX,direrror);if(!direrror)ok=fail("directory_open");}
        else{
            LOG("%s_BEFORE stage=directory_fstat\n",PREFIX);
            if(fstat(dirfd,&st)!=0||!S_ISDIR(st.st_mode)){ok=fail("directory_fstat");break;}
            stat_report("directory_fstat",st);LOG("%s_DIRECTORY_FD supported=1\n",PREFIX);
            const int rc=close(dirfd);dirfd=-1;if(rc!=0){ok=fail("directory_close");break;}
        }
        fd=open(part.c_str(),O_RDWR|O_CREAT|O_EXCL,0600);if(fd<0){ok=fail("empty_create");break;}own_part=true;
        LOG("%s_BEFORE stage=empty_fstat\n",PREFIX);
        if(fstat(fd,&st)!=0||!check_regular(st,0)){ok=fail("empty_fstat");break;}
        stat_report("empty_fstat",st);if(st.st_blocks!=0)ok=fail("empty_fstat_blocks");
        LOG("%s_BEFORE stage=empty_stat\n",PREFIX);
        if(stat(part.c_str(),&st)!=0||!check_regular(st,0)){ok=fail("empty_stat");break;}
        stat_report("empty_stat",st);if(st.st_blocks!=0)ok=fail("empty_stat_blocks");
        const unsigned char pattern[8]={0x12,0x34,0x56,0x78,0xa5,0x5a,0x00,0xff};unsigned char bytes[8]{};
        if(write(fd,pattern,sizeof(pattern))!=sizeof(pattern)||fsync(fd)!=0||lseek(fd,0,SEEK_SET)!=0||read(fd,bytes,sizeof(bytes))!=sizeof(bytes)||std::memcmp(bytes,pattern,sizeof(bytes))){ok=fail("write_readback");break;}
        if(fstat(fd,&st)!=0||!check_regular(st,sizeof(pattern))){ok=fail("written_fstat");break;}
        stat_report("written_fstat",st);
        const int c=close(fd);fd=-1;if(c!=0){ok=fail("close_owned");break;}
        if(!absent(done)||rename(part.c_str(),done.c_str())!=0){ok=fail("rename");break;}own_part=false;own_done=true;
        fd=open(done.c_str(),O_RDONLY);if(fd<0){ok=fail("reopen");break;}
        unsigned char eof=0;
        if(read(fd,bytes,sizeof(bytes))!=sizeof(bytes)||std::memcmp(bytes,pattern,sizeof(bytes))||read(fd,&eof,1)!=0||write(fd,&eof,1)>=0){ok=fail("reopen_bytes");break;}
        const int cc=close(fd);fd=-1;if(cc!=0){ok=fail("close_reopen");break;}
        if(unlink(done.c_str())!=0){ok=fail("unlink");break;}own_done=false;
        if(!absent(done)){ok=fail("unlink_stat");break;}
        LOG("%s_SMALL_WRITE bytes=8 sync=1 rename=1 reopen=1 readonly_reject=1 unlink=1\n",PREFIX);
    }while(false);
    if(dirfd>=0&&close(dirfd)!=0)ok=fail("cleanup_dirfd");
    if(fd>=0&&close(fd)!=0)ok=fail("cleanup_fd");
    if(own_part&&unlink(part.c_str())!=0)ok=fail("cleanup_part");
    if(own_done&&unlink(done.c_str())!=0)ok=fail("cleanup_done");
    if(rmdir(dir.c_str())!=0||!absent(dir))ok=fail("cleanup_dir");
    else LOG("%s_OWNED_CLEANUP rmdir=1\n",PREFIX);
    return ok;
}
bool gate(const std::string& root)
{
    // Independent read-only and owned-file checks both execute when possible.
    const bool sample=sample_gate(root);const bool owned=owned_gate(root);return sample&&owned;
}
}
#ifdef __WIIU__
int main()
{
    WHBProcInit();bool ok=false;
    if(WHBMountSdCard()){
        const char* path=WHBGetSdCardMountPath();
        if(path&&std::strcmp(path,"/vol/external01")==0){LOG("%s_MOUNT actual=1\n",PREFIX);ok=gate(std::string("fs:")+path);}else fail("mount_path");
        bool unmounted=WHBUnmountSdCard();LOG("%s_UNMOUNT actual=%u\n",PREFIX,static_cast<unsigned>(unmounted));ok=ok&&unmounted;
    }else fail("mount");
    LOG("%s_%s rc=%d\n",PREFIX,ok?"PASS":"FAIL",ok?0:1);WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();return ok?0:1;
}
#else
int main(int argc,char** argv)
{
    bool ok=argc==2&&argv[1][0]=='/'&&gate(argv[1]);LOG("%s_%s rc=%d\n",PREFIX,ok?"PASS":"FAIL",ok?0:1);return ok?0:1;
}
#endif
