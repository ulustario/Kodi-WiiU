#include "metadata.hpp"
#include <array>
#include <cstring>
#include <iostream>
#include <cstdlib>
#include <climits>

using namespace kodi_smb_offline;
static unsigned checks{};
static void check(bool result)
{
  ++checks;
  if (!result)
  {
    std::cerr << "FAIL check=" << checks << '\n';
    std::abort();
  }
}
int main()
{
  // Struttura reale C dell'ABI Kodi, avvolta dal vero FileStatus.
  STAT_STRUCTURE abi{};
  kodi::vfs::FileStatus status(&abi);
  smb2_stat_64 raw{};
  raw.smb2_ino = UINT64_C(0x123456789abcdef0);
  raw.smb2_size = UINT64_C(0x100000020);
  raw.smb2_nlink = 7;
  raw.smb2_atime = 1;
  raw.smb2_mtime = 2;
  raw.smb2_ctime = 3;
  for (uint32_t t = 0; t <= SMB2_TYPE_SOCKET; ++t)
  {
    raw.smb2_type = t;
    check(map_stat(0, raw, status));
    check(abi.fileSerialNumber == raw.smb2_ino && abi.size == raw.smb2_size);
    check(abi.accessTime == 1 && abi.modificationTime == 2 && abi.statusTime == 3);
    check(abi.isRegular == (t == SMB2_TYPE_FILE) &&
          abi.isDirectory == (t == SMB2_TYPE_DIRECTORY) &&
          abi.isSymLink == (t == SMB2_TYPE_LINK) &&
          abi.isFifo == (t == SMB2_TYPE_FIFO) &&
          abi.isCharacter == (t == SMB2_TYPE_CHARDEV) &&
          abi.isBlock == (t == SMB2_TYPE_BLOCKDEV) &&
          abi.isSocket == (t == SMB2_TYPE_SOCKET));
  }
  const auto old = abi;
  raw.smb2_type = 99;
  check(!map_stat(0, raw, status) && !std::memcmp(&old, &abi, sizeof abi));
  raw.smb2_type = SMB2_TYPE_FILE;
  check(!map_stat(-1, raw, status) && !std::memcmp(&old, &abi, sizeof abi));
  raw.smb2_atime = UINT64_MAX;
  check(!map_stat(0, raw, status) && !std::memcmp(&old, &abi, sizeof abi));

  constexpr int64_t max = INT64_MAX;
  const int64_t vals[] = {INT64_MIN, -max, -4294967274LL, -51, -1, 0,
                          1, 10, 50, 4294967274LL, 4294967328LL, max};
  // Oracolo indipendente con aritmetica larga, inclusi seek > 4 GiB.
  for (int origin : {SEEK_SET, SEEK_CUR, SEEK_END, -1})
    for (auto current : vals)
      for (auto length : vals)
        for (auto delta : vals)
        {
          int64_t out = -9;
          const __int128 expect = static_cast<__int128>(origin == SEEK_CUR ? current :
                                   origin == SEEK_END ? length : 0) + delta;
          const bool valid = current >= 0 && length >= 0 && origin >= 0 &&
                             expect >= 0 && expect <= max;
          check(seek_position(current, length, delta, origin, out) == valid);
          check(valid ? out == expect : out == -9);
        }

  const std::array<uint8_t, 9> fixture{0,1,2,3,4,5,6,7,8};
  std::array<uint8_t, 9> read{};
  int64_t pos = 0;
  while (pos < static_cast<int64_t>(fixture.size()))
  {
    uint32_t n = 99;
    check(read_size(pos, fixture.size(), 8, 4, n));
    check(n == (pos == 8 ? 1U : 4U));
    std::memcpy(read.data() + pos, fixture.data() + pos, n);
    pos += n;
  }
  check(read == fixture);
  uint32_t n = 99;
  check(read_size(pos, fixture.size(), 8, 4, n) && n == 0);
  check(read_size(max, 1, 8, 4, n) && n == 0);
  check(read_size(0, max, SIZE_MAX, UINT32_MAX, n) && n == INT_MAX);
  check(read_size(0, max, 0, 4, n) && n == 0);
  n = 99;
  check(!read_size(-1, 8, 3, 4, n) && n == 99);
  check(!read_size(0, 8, 3, 0, n) && n == 99);
  std::cout << "KODI_SMB_VFS_OFFLINE PASS checks=" << checks << " network=0\n";
}
