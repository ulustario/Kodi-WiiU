#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 2 ]]
mkdir -p "$1" "$2"
work="$(cd "$1" && pwd -P)"
out="$(cd "$2" && pwd -P)"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
printf '%s  %s\n' c053b5deeedea89df7be217bda1f24ecfb87df02e97531b88c1ac5138bda0617 "$DEVKITPRO/wut/include/coreinit/filesystem.h" | sha256sum -c | tee "$out/wut-header-proof.txt"
dkp-pacman -Q wut > "$out/wut-version.txt"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 2 ]]
"$DEVKITPPC/bin/powerpc-eabi-readelf" -h "${output_files[0]}" | tee "$out/target-elf.txt"
grep -F 'big endian' "$out/target-elf.txt"
grep -F 'PowerPC' "$out/target-elf.txt"
"$DEVKITPPC/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in FSAddClient FSDelClient FSInitCmdBlock FSGetMountSource FSMount FSUnmount FSOpenFile FSReadFile FSCloseFile; do
    grep -Eq "[[:space:]]${symbol}$" "$out/linked-symbols.txt"
done
cp "${output_files[1]}" "$out/cemu-sd-remount-gate.rpx"
cp "$work/gate/cemu-sd-remount-gate.map" "$out/"
printf '%s\n' "$head" > "$out/source-commit.txt"
(cd "$out" && sha256sum cemu-sd-remount-gate.rpx > SHA256SUMS)
python3 -B "$repo/kodi-local-file-playback-gate/generate_fixtures.py" "$repo/ffcodec-mp4-gate/source/fixture_mp4.h" "$out/sd-fixtures"
(cd "$out/sd-fixtures" && sha256sum sample.mp4 tiny.mp4 malformed.mp4 oversize.mp4 > "$out/sd-fixtures.sha256")
echo "CEMU_SD_REMOUNT_BUILD_PASS (native execution not tested)"
