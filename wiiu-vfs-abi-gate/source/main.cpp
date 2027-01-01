// SPDX-License-Identifier: GPL-2.0-or-later
// Real local POSIX/WUT ABI, not yet Kodi CFile or SMB.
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
static_assert(sizeof(off_t)==8,"64-bit file offsets required");
static_assert(sizeof(((struct stat*)nullptr)->st_size)==8,"64-bit stat size required");
static_assert(std::numeric_limits<ssize_t>::is_signed,"signed ssize_t required");
#ifdef __WIIU__
static_assert(sizeof(void*)==4 && sizeof(ssize_t)==4,"PPC32 ABI");
#endif

namespace {
constexpr unsigned SAMPLE_BYTES=10061;
constexpr std::uint32_t SAMPLE_CRC=0xd764e49b;
constexpr off_t FAR_OFFSET=static_cast<off_t>(INT64_C(0x80000010));
std::uint8_t sample[SAMPLE_BYTES];
bool fail(const char* stage)
{
    LOG("KODI_WIIU_VFS_FAIL stage=%s errno=%d\n",stage,errno);
    return false;
}
std::uint32_t crc32(const std::uint8_t* p,unsigned n)
{
    std::uint32_t crc=0xffffffffu;
    while(n--){crc^=*p++;for(unsigned b=0;b<8;++b)crc=(crc>>1)^((crc&1)?0xedb88320u:0);}
    return crc^0xffffffffu;
}
bool read_exact(int fd,void* ptr,std::size_t n)
{
    auto* out=static_cast<std::uint8_t*>(ptr);
    unsigned attempts=0;
    while(n){if(++attempts>20000)return false;const ssize_t count=read(fd,out,n);if(count<0&&errno==EINTR)continue;if(count<=0||static_cast<std::size_t>(count)>n)return false;out+=count;n-=static_cast<std::size_t>(count);}
    return true;
}
bool write_exact(int fd,const void* ptr,std::size_t n)
{
    auto* in=static_cast<const std::uint8_t*>(ptr);
    unsigned attempts=0;
    while(n){if(++attempts>256)return false;const ssize_t count=write(fd,in,n);if(count<0&&errno==EINTR)continue;if(count<=0||static_cast<std::size_t>(count)>n)return false;in+=count;n-=static_cast<std::size_t>(count);}
    return true;
}
bool absent(const std::string& path)
{
    struct stat s{};
    errno=0;
    return stat(path.c_str(),&s)==-1 && errno==ENOENT;
}
bool directory_has(const std::string& root,const char* name)
{
    DIR* dir=opendir(root.c_str());if(!dir)return false;
    bool found=false;unsigned count=0;
    while(count++<4096){errno=0;auto* entry=readdir(dir);if(!entry){if(errno)found=false;break;}if(std::strcmp(entry->d_name,name)==0)found=true;}
    return closedir(dir)==0 && found && count<=4096;
}
bool read_gate(const std::string& root)
{
    const std::string path=root+"/sample.mp4";
    struct stat path_st{};
    if(stat(path.c_str(),&path_st)!=0||!S_ISREG(path_st.st_mode)||path_st.st_size!=SAMPLE_BYTES)return fail("path_stat");
    if(!directory_has(root,"sample.mp4"))return fail("directory_read");
    LOG("KODI_WIIU_VFS_DIRECTORY sample=1 stat_size=%u\n",SAMPLE_BYTES);
    int fd=open(path.c_str(),O_RDONLY);if(fd<0)return fail("open_read");
    bool ok=false;
    do {
        struct stat fd_st{};
        if(fstat(fd,&fd_st)!=0||!S_ISREG(fd_st.st_mode)||fd_st.st_size!=SAMPLE_BYTES){fail("fstat");break;}
        if(!read_exact(fd,sample,sizeof(sample))||crc32(sample,sizeof(sample))!=SAMPLE_CRC){fail("read_crc");break;}
        std::uint8_t byte=0;
        if(read(fd,&byte,1)!=0){fail("read_eof");break;}
        // Independent random-access check against actual preceding read.
        std::uint8_t part[37]{};
        if(lseek(fd,123,SEEK_SET)!=123||!read_exact(fd,part,sizeof(part))||std::memcmp(part,sample+123,sizeof(part))!=0){fail("seek_read");break;}
        if(lseek(fd,0,SEEK_END)!=SAMPLE_BYTES||lseek(fd,-1,SEEK_SET)!=-1){fail("seek_end_negative");break;}
        LOG("KODI_WIIU_VFS_READ bytes=%u crc=%08x seek=1 eof=1 negative_seek=1\n",SAMPLE_BYTES,SAMPLE_CRC);
        // Moving the read-only cursor never writes or allocates a huge file.
        // This is a bounded capability observation, not proof of >2GiB media.
        errno=0;const off_t far=lseek(fd,FAR_OFFSET,SEEK_SET);const int far_errno=errno;
        if(far==FAR_OFFSET){if(read(fd,&byte,1)!=0){fail("far_seek_eof");break;}LOG("KODI_WIIU_VFS_FAR_SEEK accepted=1 eof=1\n");}
        else if(far==-1){LOG("KODI_WIIU_VFS_FAR_SEEK accepted=0 errno=%d\n",far_errno);}
        else {fail("far_seek_truncated");break;}
        if(lseek(fd,0,SEEK_SET)!=0||!read_exact(fd,&byte,1)||byte!=sample[0]){fail("seek_restore");break;}
        ok=true;
    }while(false);
    if(close(fd)!=0)ok=fail("close_read");
    return ok;
}
bool write_gate(const std::string& root)
{
    const std::string dir=root+"/wiiu-vfs-probe.dir";
    const std::string part=dir+"/data.part",done=dir+"/data.done";
    // Never overwrite or remove any pre-existing directory on a real SD card.
    if(mkdir(dir.c_str(),0700)!=0)return fail("mkdir_exclusive");
    int fd=-1;bool own_part=false,own_done=false,ok=false;
    std::uint8_t pattern[64]{};for(unsigned i=0;i<sizeof(pattern);++i)pattern[i]=static_cast<std::uint8_t>(i*53+7);
    do {
        fd=open(part.c_str(),O_RDWR|O_CREAT|O_EXCL,0600);if(fd<0){fail("open_exclusive");break;}own_part=true;
        if(!write_exact(fd,pattern,sizeof(pattern))||fsync(fd)!=0){fail("write_sync");break;}
        std::uint8_t readback[64]{};
        if(lseek(fd,0,SEEK_SET)!=0||!read_exact(fd,readback,sizeof(readback))||std::memcmp(pattern,readback,sizeof(pattern))!=0){fail("write_readback");break;}
        if(ftruncate(fd,31)!=0||fsync(fd)!=0){fail("truncate_sync");break;}
        struct stat st{};
        if(fstat(fd,&st)!=0||st.st_size!=31){fail("truncate_fstat");break;}
        const int close_rc=close(fd);fd=-1;if(close_rc!=0){fail("close_write");break;}
        if(!absent(done)||rename(part.c_str(),done.c_str())!=0){fail("rename");break;}own_part=false;own_done=true;
        if(!absent(part)||stat(done.c_str(),&st)!=0||st.st_size!=31||!directory_has(dir,"data.done")){fail("rename_stat");break;}
        fd=open(done.c_str(),O_RDONLY);if(fd<0){fail("reopen");break;}
        std::uint8_t shortened[31]{},extra=0;
        if(!read_exact(fd,shortened,sizeof(shortened))||std::memcmp(pattern,shortened,sizeof(shortened))!=0||read(fd,&extra,1)!=0){fail("reopen_bytes");break;}
        if(write(fd,&extra,1)>=0){fail("readonly_write");break;}
        const int close_rc2=close(fd);fd=-1;if(close_rc2!=0){fail("close_reopen");break;}
        if(unlink(done.c_str())!=0){fail("unlink");break;}own_done=false;
        if(!absent(done)){fail("unlink_stat");break;}
        fd=open(done.c_str(),O_RDONLY);
        if(fd>=0){fail("missing_open");break;}
        ok=true;
    }while(false);
    if(fd>=0&&close(fd)!=0)ok=fail("cleanup_close");
    if(own_part&&unlink(part.c_str())!=0)ok=fail("cleanup_part");
    if(own_done&&unlink(done.c_str())!=0)ok=fail("cleanup_done");
    if(rmdir(dir.c_str())!=0||!absent(dir))ok=fail("cleanup_dir");
    if(ok)LOG("KODI_WIIU_VFS_WRITE bytes=64 truncate=31 sync=1 rename=1 reopen=1 unlink=1 rmdir=1\n");
    return ok;
}
bool gate(const std::string& root)
{
    LOG("KODI_WIIU_VFS_ABI off_t=%u stat_size=%u ssize_t=%u\n",static_cast<unsigned>(sizeof(off_t)),static_cast<unsigned>(sizeof(((struct stat*)nullptr)->st_size)),static_cast<unsigned>(sizeof(ssize_t)));
    return read_gate(root)&&write_gate(root);
}
}
#ifdef __WIIU__
int main()
{
    WHBProcInit();bool ok=false;
    if(WHBMountSdCard()){
        const char* path=WHBGetSdCardMountPath();
        if(path&&std::strcmp(path,"/vol/external01")==0){LOG("KODI_WIIU_VFS_MOUNT actual=1\n");ok=gate(std::string("fs:")+path);}
        else fail("mount_path");
        const bool unmounted=WHBUnmountSdCard();
        if(unmounted)LOG("KODI_WIIU_VFS_UNMOUNT actual=1\n");else fail("unmount");
        ok=ok&&unmounted;
    }else fail("mount");
    LOG("KODI_WIIU_VFS_%s rc=%d\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();return ok?0:1;
}
#else
int main(int argc,char** argv)
{
    bool ok=argc==2&&argv[1][0]=='/'&&gate(argv[1]);
    LOG("KODI_WIIU_VFS_%s rc=%d\n",ok?"PASS":"FAIL",ok?0:1);return ok?0:1;
}
#endif
