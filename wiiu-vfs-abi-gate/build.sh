#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 2 ]]
mkdir -p "$1" "$2"
work="$(cd "$1" && pwd -P)"; out="$(cd "$2" && pwd -P)"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
cxx="$DEVKITPPC/bin/powerpc-eabi-g++"
flags=(-std=c++17 -O2 -Wall -Wextra -Werror -mcpu=750 -meabi -mhard-float -DESPRESSO -D__WIIU__ -D__WUT__ -I"$DEVKITPRO/wut/include")
link=(-L"$DEVKITPRO/wut/lib" -L"$DEVKITPRO/portlibs/wiiu/lib" -L"$DEVKITPRO/portlibs/ppc/lib" -specs="$DEVKITPRO/wut/share/wut.specs" -lwut -lm)
"$cxx" --version > "$out/compiler-version.txt"
dkp-pacman -Q devkitPPC wut devkitppc-newlib > "$out/toolchain.txt"
"$cxx" "${flags[@]}" "$root/source/abi_probe.cpp" "${link[@]}" -o "$work/required.elf" > "$out/required-link.log" 2>&1
"$DEVKITPPC/bin/powerpc-eabi-readelf" -h "$work/required.elf" > "$out/required-elf.txt"
grep -F 'big endian' "$out/required-elf.txt";grep -F 'PowerPC' "$out/required-elf.txt"
printf '%s\n' 'KODI_WIIU_VFS_REQUIRED_LINK_PASS stat/fstat/lseek/open/close/read/write/fsync/ftruncate/rename/unlink/opendir/readdir/closedir/mkdir/rmdir off_t64 stat_size64 ssize32' | tee "$out/capabilities.txt"
# Optional capabilities are observed independently, not injected or simulated.
for feature in stat64 fstat64 lseek64 ioctl posix_fadvise fdatasync;do
  case "$feature" in
    stat64|fstat64) header='#include <sys/stat.h>' ;;
    ioctl) header='#include <sys/ioctl.h>' ;;
    posix_fadvise) header='#include <fcntl.h>' ;;
    *) header='#include <unistd.h>' ;;
  esac
  printf '%s\n' "$header" "static auto volatile p = &$feature;" 'int main(){return p==nullptr;}' > "$work/$feature.cpp"
  if "$cxx" "${flags[@]}" "$work/$feature.cpp" "${link[@]}" -o "$work/$feature.elf" > "$out/$feature-link.log" 2>&1;then state=available;else state=unavailable;fi
  printf 'KODI_WIIU_VFS_OPTIONAL_LINK %s=%s\n' "$feature" "$state" | tee -a "$out/capabilities.txt"
done
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt";[[ "${#output_files[@]}" -eq 2 ]]
"$DEVKITPPC/bin/powerpc-eabi-readelf" -h "${output_files[0]}" > "$out/target-elf.txt"
grep -F 'big endian' "$out/target-elf.txt";grep -F 'PowerPC' "$out/target-elf.txt"
"$DEVKITPPC/bin/powerpc-eabi-nm" -C --defined-only "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in WHBMountSdCard WHBUnmountSdCard stat fstat lseek open close read write fsync ftruncate rename unlink opendir readdir closedir mkdir rmdir;do
  grep -Eq "[[:space:]]${symbol}$" "$out/linked-symbols.txt"
done
cp "${output_files[1]}" "$out/wiiu-vfs-abi-gate.rpx";cp "$work/gate/wiiu-vfs-abi-gate.map" "$out/"
printf '%s\n' "$head" > "$out/source-commit.txt"
(cd "$out" && sha256sum wiiu-vfs-abi-gate.rpx > SHA256SUMS)
python3 -B "$repo/kodi-local-file-playback-gate/generate_fixtures.py" "$repo/ffcodec-mp4-gate/source/fixture_mp4.h" "$out/sd-fixtures"
(cd "$out/sd-fixtures" && sha256sum sample.mp4 tiny.mp4 malformed.mp4 oversize.mp4 > "$out/sd-fixtures.sha256")
echo 'KODI_WIIU_VFS_ABI_BUILD_PASS (native execution not yet verified)'
