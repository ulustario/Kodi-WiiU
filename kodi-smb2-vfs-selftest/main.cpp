#include "../kodi-smb2-vfs-offline/metadata.hpp"
#include "seek_cases.hpp"
#include <cstdio>
#include <climits>
#include <cstring>
#include <array>
#ifdef __WIIU__
#include <coreinit/debug.h>
#include <whb/proc.h>
static_assert(sizeof(void*) == 4 && __BYTE_ORDER__ == __ORDER_BIG_ENDIAN__);
#define REPORT OSReport
#else
#define REPORT std::printf
#endif
extern "C" bool kodi_smb_offline_stat(int, const smb2_stat_64&, STAT_STRUCTURE&);
extern "C" bool kodi_smb_offline_entry(const smb2_stat_64&, const std::string&,
                                       const std::string&, kodi::vfs::CDirEntry&);
extern "C" int64_t kodi_smb_offline_size(const kodi::vfs::CDirEntry&);
extern "C" bool kodi_smb_offline_seek(int64_t,int64_t,int64_t,int,int64_t&);
extern "C" bool kodi_smb_offline_read_size(int64_t,int64_t,size_t,uint32_t,uint32_t&);

static unsigned checks = 0;
static bool check(bool value)
{
  ++checks;
  if (!value) REPORT("KODI_SMB_VFS_SELFTEST_BAD check=%u\n", checks);
  return value;
}
#define CHECK(x) if (!check(x)) return false
static bool test()
{
  STAT_STRUCTURE status{};
  smb2_stat_64 s{};
  s.smb2_size = UINT64_C(0x100000020);
  s.smb2_ino = UINT64_C(0x123456789abcdef0);
  s.smb2_nlink = 7;
  s.smb2_atime = 1; s.smb2_mtime = 2; s.smb2_ctime = 3;
  for (uint32_t t=0; t<=SMB2_TYPE_SOCKET; ++t)
  {
    s.smb2_type=t;
    CHECK(kodi_smb_offline_stat(0,s,status));
    CHECK(status.size==s.smb2_size && status.fileSerialNumber==s.smb2_ino);
    CHECK(status.accessTime==1 && status.modificationTime==2 && status.statusTime==3);
    CHECK(status.isRegular==(t==SMB2_TYPE_FILE) &&
          status.isDirectory==(t==SMB2_TYPE_DIRECTORY) &&
          status.isSymLink==(t==SMB2_TYPE_LINK) &&
          status.isFifo==(t==SMB2_TYPE_FIFO) &&
          status.isCharacter==(t==SMB2_TYPE_CHARDEV) &&
          status.isBlock==(t==SMB2_TYPE_BLOCKDEV) &&
          status.isSocket==(t==SMB2_TYPE_SOCKET));
  }
  std::array<unsigned char,sizeof(status)> old{};
  std::memcpy(old.data(),&status,sizeof status);
  s.smb2_type=99;
  CHECK(!kodi_smb_offline_stat(0,s,status) && !std::memcmp(old.data(),&status,sizeof status));
  s.smb2_type=SMB2_TYPE_FILE;
  CHECK(!kodi_smb_offline_stat(-1,s,status) && !std::memcmp(old.data(),&status,sizeof status));
  s.smb2_atime=UINT64_MAX;
  CHECK(!kodi_smb_offline_stat(0,s,status) && !std::memcmp(old.data(),&status,sizeof status));
  kodi::vfs::CDirEntry entry;
  CHECK(kodi_smb_offline_entry(s,"synthetic","memory/synthetic",entry));
  CHECK(entry.Label()=="synthetic" && entry.Path()=="memory/synthetic" && !entry.IsFolder() &&
        kodi_smb_offline_size(entry)==static_cast<int64_t>(s.smb2_size) && entry.DateTime()==2);
  s.smb2_type=SMB2_TYPE_DIRECTORY; s.smb2_size=0;
  CHECK(kodi_smb_offline_entry(s,"folder","memory/folder",entry));
  CHECK(entry.IsFolder() && entry.Label()=="folder" && entry.Size()==0);
  s.smb2_type=SMB2_TYPE_LINK;
  CHECK(!kodi_smb_offline_entry(s,"bad","memory/bad",entry) && entry.IsFolder() && entry.Label()=="folder");
  s.smb2_type=SMB2_TYPE_FILE; s.smb2_size=UINT64_MAX;
  CHECK(!kodi_smb_offline_entry(s,"bad","memory/bad",entry) && entry.IsFolder() && entry.Label()=="folder");
  s.smb2_size=0; s.smb2_mtime=UINT64_MAX;
  CHECK(!kodi_smb_offline_entry(s,"bad","memory/bad",entry) && entry.IsFolder() && entry.Label()=="folder");
  unsigned valid=0,rejected=0;
  for (const auto& row:seek_cases)
  {
    int64_t result=-9;
    CHECK(kodi_smb_offline_seek(row.current,row.length,row.delta,row.origin,result)==row.valid);
    CHECK(result==row.expected);
    if(row.valid) ++valid; else ++rejected;
  }
  REPORT("KODI_SMB_VFS_SELFTEST_SEEK vectors=%u valid=%u rejected=%u\n",
         static_cast<unsigned>(std::size(seek_cases)),valid,rejected);
  const std::array<uint8_t,9> fixture{0,1,2,3,4,5,6,7,8};
  std::array<uint8_t,9> copied{};
  int64_t pos=0;
  while(pos<static_cast<int64_t>(fixture.size()))
  {
    uint32_t n=99;
    CHECK(kodi_smb_offline_read_size(pos,fixture.size(),8,4,n));
    CHECK(n==(pos==8?1U:4U));
    std::memcpy(copied.data()+pos,fixture.data()+pos,n);
    pos+=n;
  }
  CHECK(copied==fixture);
  uint32_t n=99;
  CHECK(kodi_smb_offline_read_size(pos,fixture.size(),8,4,n) && n==0);
  CHECK(kodi_smb_offline_read_size(INT64_MAX,1,8,4,n) && n==0);
  CHECK(kodi_smb_offline_read_size(0,INT64_MAX,SIZE_MAX,UINT32_MAX,n) && n==INT_MAX);
  CHECK(kodi_smb_offline_read_size(0,INT64_MAX,0,4,n) && n==0);
  n=99;
  CHECK(!kodi_smb_offline_read_size(-1,8,3,4,n) && n==99);
  CHECK(!kodi_smb_offline_read_size(0,8,3,0,n) && n==99);
  return true;
}
int main()
{
#ifdef __WIIU__
  WHBProcInit();
#endif
  const bool ok=test();
  REPORT("KODI_SMB_VFS_SELFTEST_%s checks=%u network=0 rc=%d\n",
         ok?"PASS":"FAIL",checks,ok?0:1);
#ifdef __WIIU__
  WHBProcShutdown();
#endif
  return ok?0:1;
}
