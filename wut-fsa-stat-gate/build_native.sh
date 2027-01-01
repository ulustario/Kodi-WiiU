#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]];src="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == 0e216c360a305f2fa9ff7eca948132204bfc13ae ]]
printf '%s\n' "$head" > "$out/source-commit.txt"
dkp-pacman -Q devkitPPC wut devkitppc-newlib > "$out/toolchain.txt"
grep -Fx 'wut 1.9.2-1' "$out/toolchain.txt"
python3 -B "$root/prepare_source.py" "$src" "$work/staged" "$out"
# Exact original boundary test unchanged; use same native ABI headers as the
# installed WUT library and the pinned upstream declaration.
boundary="$repo/wiiu-vfs-boundary-gate/source/main.cpp"
printf '%s\n' 'e363541aebda9cc282c66370b371cba5f8403105744281e85e7adec577b8c275  '"$boundary" \
 'c053b5deeedea89df7be217bda1f24ecfb87df02e97531b88c1ac5138bda0617  '"$DEVKITPRO/wut/include/coreinit/filesystem.h" \
 '063236668a6d1c721fe83cd15b0dab87f3f281cbc248aaee434ece5ffa1223dd  '"$DEVKITPRO/wut/include/coreinit/filesystem_fsa.h" | sha256sum -c --strict | tee "$out/abi-source-proof.txt"
ppc="$DEVKITPPC/bin/powerpc-eabi"
# The installed archive must actually contain the original translator; the
# separate target directly links the complete one-line-corrected source TU.
"$ppc-nm" --defined-only "$DEVKITPRO/wut/lib/libwut.a" > "$out/wut-original-archive-symbols.txt"
grep -Eq '^[[:xdigit:]]+[[:space:]]+T[[:space:]]+__wut_fsa_translate_stat$' "$out/wut-original-archive-symbols.txt"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DPATCHED_STAGE="$work/staged" -DBOUNDARY_SOURCE="$boundary"
cmake --build "$work/gate" --parallel "$(nproc)" 2>&1 | tee "$out/native-link.log"
mapfile -t output_files < "$work/gate/gate-files.txt";[[ ${#output_files[@]} == 2 ]]
"$ppc-readelf" -h "${output_files[0]}" > "$out/target-elf.txt"
grep -F 'ELF32' "$out/target-elf.txt";grep -F 'big endian' "$out/target-elf.txt";grep -F 'PowerPC' "$out/target-elf.txt"
"$ppc-nm" --defined-only "${output_files[0]}" > "$out/linked-symbols.txt"
for sym in __wut_fsa_translate_stat __wut_fsa_translate_stat_mode __wut_fsa_translate_error WHBMountSdCard WHBUnmountSdCard stat fstat lseek open close read write fsync rename unlink mkdir rmdir;do
  [[ $(grep -Ec "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$sym$" "$out/linked-symbols.txt") == 1 ]] || { echo "Missing or ambiguous genuine symbol $sym";exit 1; }
done
map="$work/gate/wiiu-vfs-boundary-statfix.map"
grep -F '/staged/libraries/wutdevoptab/devoptab_fsa_utils.o' "$map" > "$out/corrected-linked-object.txt"
if grep -E 'libwut\.a\([^)]*devoptab_fsa_utils[^)]*\)' "$map";then echo 'Original utils archive member unexpectedly selected';exit 1;fi
cp "$map" "$out/";cp "${output_files[1]}" "$out/wiiu-vfs-boundary-statfix.rpx"
(cd "$out" && sha256sum wiiu-vfs-boundary-statfix.rpx > SHA256SUMS)
python3 -B "$repo/kodi-local-file-playback-gate/generate_fixtures.py" "$repo/ffcodec-mp4-gate/source/fixture_mp4.h" "$out/sd-fixtures"
(cd "$out/sd-fixtures" && sha256sum sample.mp4 tiny.mp4 malformed.mp4 oversize.mp4 > "$out/sd-fixtures.sha256")
echo 'KODI_WUT_STAT_NATIVE_BUILD_PASS (same boundary guest not yet executed)'
