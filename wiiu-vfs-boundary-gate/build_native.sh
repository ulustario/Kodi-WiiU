#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 2 ]];mkdir -p "$1" "$2";work="$(realpath "$1")";out="$(realpath "$2")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
printf '%s\n' "$head" > "$out/source-commit.txt"
dkp-pacman -Q devkitPPC wut devkitppc-newlib > "$out/toolchain.txt"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)" 2>&1 | tee "$out/native-link.log"
mapfile -t output_files < "$work/gate/gate-files.txt";[[ ${#output_files[@]} == 2 ]]
"$DEVKITPPC/bin/powerpc-eabi-readelf" -h "${output_files[0]}" > "$out/target-elf.txt"
grep -F 'ELF32' "$out/target-elf.txt";grep -F 'big endian' "$out/target-elf.txt";grep -F 'PowerPC' "$out/target-elf.txt"
"$DEVKITPPC/bin/powerpc-eabi-nm" --defined-only "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in WHBMountSdCard WHBUnmountSdCard stat fstat lseek open close read write fsync rename unlink mkdir rmdir;do
  grep -Eq "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$symbol$" "$out/linked-symbols.txt" || { echo "Missing genuine filesystem symbol $symbol";exit 1; }
done
# This boundary intentionally contains no ftruncate call, no large write;
# the separate original truncate diagnostic remains unchanged.
cp "${output_files[1]}" "$out/wiiu-vfs-boundary-gate.rpx";cp "$work/gate/wiiu-vfs-boundary-gate.map" "$out/"
(cd "$out" && sha256sum wiiu-vfs-boundary-gate.rpx > SHA256SUMS)
python3 -B "$repo/kodi-local-file-playback-gate/generate_fixtures.py" "$repo/ffcodec-mp4-gate/source/fixture_mp4.h" "$out/sd-fixtures"
(cd "$out/sd-fixtures" && sha256sum sample.mp4 tiny.mp4 malformed.mp4 oversize.mp4 > "$out/sd-fixtures.sha256")
echo 'KODI_WIIU_VFS_BOUNDARY_NATIVE_BUILD_PASS (guest execution not verified)'
