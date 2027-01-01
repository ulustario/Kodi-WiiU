#include "../kodi-smb2-vfs-offline/metadata.hpp"
#include <cassert>
#include <iostream>

extern "C" bool kodi_smb_offline_stat(int, const smb2_stat_64&, STAT_STRUCTURE&);
extern "C" bool kodi_smb_offline_entry(const smb2_stat_64&, const std::string&,
                                       const std::string&, kodi::vfs::CDirEntry&);
extern "C" int64_t kodi_smb_offline_size(const kodi::vfs::CDirEntry&);
int main()
{
  smb2_stat_64 raw{};
  raw.smb2_size = UINT64_C(0x100000020);
  raw.smb2_ino = UINT64_C(0x100000030);
  raw.smb2_mtime = 42;
  STAT_STRUCTURE status{};
  assert(kodi_smb_offline_stat(0, raw, status));
  assert(status.size == raw.smb2_size && status.fileSerialNumber == raw.smb2_ino &&
         status.isRegular && !status.isDirectory);
  kodi::vfs::CDirEntry entry;
  assert(kodi_smb_offline_entry(raw, "synthetic", "memory/synthetic", entry));
  assert(entry.Label() == "synthetic" && entry.Path() == "memory/synthetic" &&
         !entry.IsFolder() && kodi_smb_offline_size(entry) == static_cast<int64_t>(raw.smb2_size) &&
         entry.DateTime() == 42);
  raw.smb2_type = SMB2_TYPE_DIRECTORY;
  raw.smb2_size = 0;
  assert(kodi_smb_offline_entry(raw, "folder", "memory/folder", entry));
  assert(entry.IsFolder() && entry.Label() == "folder" && entry.Size() == 0);
  raw.smb2_type = SMB2_TYPE_LINK;
  assert(!kodi_smb_offline_entry(raw, "bad", "memory/bad", entry));
  assert(entry.IsFolder() && entry.Label() == "folder");
  raw.smb2_type = SMB2_TYPE_FILE;
  raw.smb2_size = UINT64_MAX;
  assert(!kodi_smb_offline_entry(raw, "bad", "memory/bad", entry));
  assert(entry.IsFolder() && entry.Label() == "folder");
  raw.smb2_size = 0;
  raw.smb2_mtime = UINT64_MAX;
  assert(!kodi_smb_offline_entry(raw, "bad", "memory/bad", entry));
  assert(entry.IsFolder() && entry.Label() == "folder");
  std::cout << "KODI_SMB_VFS_ENTRY_HOST_PASS positive=3 negative=3 network=0\n";
}
