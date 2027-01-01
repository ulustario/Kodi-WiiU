#pragma once
#include <kodi/Filesystem.h>
#include <smb2/smb2.h>
#include <smb2/libsmb2.h>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <limits>

namespace kodi_smb_offline
{
// Adatta metadati già disponibili; non crea sessioni né invoca libsmb2.
inline bool map_stat(int result, const smb2_stat_64& source, kodi::vfs::FileStatus& out)
{
  if (result != 0 || source.smb2_type > SMB2_TYPE_SOCKET)
    return false;
  const auto maxTime = static_cast<uint64_t>(std::numeric_limits<time_t>::max());
  if (source.smb2_atime > maxTime || source.smb2_mtime > maxTime ||
      source.smb2_ctime > maxTime)
    return false;

  // FileStatus espone secondi interi, non nanosecondi.
  out.SetDeviceId(0);
  out.SetFileSerialNumber(source.smb2_ino);
  out.SetSize(source.smb2_size);
  out.SetAccessTime(static_cast<time_t>(source.smb2_atime));
  out.SetModificationTime(static_cast<time_t>(source.smb2_mtime));
  out.SetStatusTime(static_cast<time_t>(source.smb2_ctime));
  out.SetIsRegular(source.smb2_type == SMB2_TYPE_FILE);
  out.SetIsDirectory(source.smb2_type == SMB2_TYPE_DIRECTORY);
  out.SetIsSymLink(source.smb2_type == SMB2_TYPE_LINK);
  out.SetIsFifo(source.smb2_type == SMB2_TYPE_FIFO);
  out.SetIsCharacter(source.smb2_type == SMB2_TYPE_CHARDEV);
  out.SetIsBlock(source.smb2_type == SMB2_TYPE_BLOCKDEV);
  out.SetIsSocket(source.smb2_type == SMB2_TYPE_SOCKET);
  return true;
}

// Calcolo separato dalla chiamata di trasporto; nessuna modifica su errore.
inline bool seek_position(int64_t current, int64_t length, int64_t delta,
                          int origin, int64_t& next)
{
  if (current < 0 || length < 0)
    return false;
  int64_t base;
  switch (origin)
  {
    case SEEK_SET: base = 0; break;
    case SEEK_CUR: base = current; break;
    case SEEK_END: base = length; break;
    default: return false;
  }
  if (delta < -base || delta > std::numeric_limits<int64_t>::max() - base)
    return false;
  next = base + delta;
  return true;
}

// Limite una richiesta di lettura locale al formato uint32_t/int dell'API.
inline bool read_size(int64_t current, int64_t length, size_t requested,
                      uint32_t maximum, uint32_t& count)
{
  if (current < 0 || length < 0 || maximum == 0)
    return false;
  if (current >= length || requested == 0)
  {
    count = 0;
    return true;
  }
  const uint64_t limit = std::min<uint64_t>(maximum, std::numeric_limits<int>::max());
  count = static_cast<uint32_t>(std::min({static_cast<uint64_t>(length - current),
                                        static_cast<uint64_t>(requested), limit}));
  return true;
}
}
