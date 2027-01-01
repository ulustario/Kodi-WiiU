#include "../kodi-smb2-vfs-offline/metadata.hpp"
#include <kodi/addon-instance/VFS.h>
#include <type_traits>

using Vfs = kodi::addon::CInstanceVFS;
using Handle = kodi::addon::VFSFileHandle;
using Url = kodi::addon::VFSUrl;
using Status = kodi::vfs::FileStatus;
using Entry = kodi::vfs::CDirEntry;
static_assert(std::is_same_v<decltype(&Vfs::Open), Handle(Vfs::*)(const Url&)>);
static_assert(std::is_same_v<decltype(&Vfs::Read), ssize_t(Vfs::*)(Handle, uint8_t*, size_t)>);
static_assert(std::is_same_v<decltype(&Vfs::Close), bool(Vfs::*)(Handle)>);
static_assert(std::is_same_v<decltype(&Vfs::Seek), int64_t(Vfs::*)(Handle, int64_t, int)>);
static_assert(std::is_same_v<decltype(&Vfs::GetLength), int64_t(Vfs::*)(Handle)>);
static_assert(std::is_same_v<decltype(&Vfs::GetPosition), int64_t(Vfs::*)(Handle)>);
static_assert(std::is_same_v<decltype(&Vfs::Stat), int(Vfs::*)(const Url&, Status&)>);
static_assert(std::is_same_v<decltype(&Vfs::GetDirectory),
                            bool(Vfs::*)(const Url&, std::vector<Entry>&, Vfs::CVFSCallbacks)>);

// Oggetti reali dell'ABI Kodi; nessuna istanza VFS o sessione SMB.
extern "C" bool kodi_smb_offline_stat(int result, const smb2_stat_64& source,
                                      STAT_STRUCTURE& destination)
{
  Status status(&destination);
  return kodi_smb_offline::map_stat(result, source, status);
}

// Il chiamante fornisce già nome e percorso. Nessuna risoluzione di rete.
extern "C" bool kodi_smb_offline_entry(const smb2_stat_64& source,
                                       const std::string& label,
                                       const std::string& path, Entry& out)
{
  if (source.smb2_type != SMB2_TYPE_FILE && source.smb2_type != SMB2_TYPE_DIRECTORY)
    return false;
  if (source.smb2_size > static_cast<uint64_t>(INT64_MAX) ||
      source.smb2_mtime > static_cast<uint64_t>(std::numeric_limits<time_t>::max()))
    return false;
  out = Entry(label, path, source.smb2_type == SMB2_TYPE_DIRECTORY,
              static_cast<int64_t>(source.smb2_size), static_cast<time_t>(source.smb2_mtime));
  return true;
}

extern "C" int64_t kodi_smb_offline_size(const Entry& entry)
{
  return entry.Size();
}
extern "C" bool kodi_smb_offline_seek(int64_t current, int64_t length,
                                      int64_t delta, int origin, int64_t& next)
{
  return kodi_smb_offline::seek_position(current, length, delta, origin, next);
}
extern "C" bool kodi_smb_offline_read_size(int64_t current, int64_t length,
                                           size_t requested, uint32_t maximum, uint32_t& count)
{
  return kodi_smb_offline::read_size(current, length, requested, maximum, count);
}
