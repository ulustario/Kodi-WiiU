#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
if [[ $# != 2 ]]; then
    echo "Uso: bash h264-gate/build.sh <build-dir> <artifact-dir>" >&2
    exit 2
fi
mkdir -p "$1" "$2"
build="$(cd "$1" && pwd)"
out="$(cd "$2" && pwd)"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
test -f "$DEVKITPRO/cmake/WiiU.cmake"
test -x "$DEVKITPPC/bin/powerpc-eabi-gcc"
# Il checkout nel container conserva l’UID del runner. Autorizzazione solo
# per questo percorso fisico, soltanto nella singola invocazione Git.
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    : "${GITHUB_WORKSPACE:?GITHUB_WORKSPACE non definito}"
    : "${GITHUB_SHA:?GITHUB_SHA non definito}"
    [[ "$(cd "$GITHUB_WORKSPACE" && pwd -P)" == "$repo" ]]
fi
[[ "$(git -c safe.directory="$repo" -C "$repo" rev-parse --show-toplevel)" == "$repo" ]]
source_sha="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$source_sha" == "$GITHUB_SHA" ]]
fi
{
    printf 'configured_container=%s\n' "${H264_CONTAINER_IMAGE:-local-unverified}"
    printf 'source=%s\n' "$source_sha"
    dkp-pacman -Q
    "$DEVKITPPC/bin/powerpc-eabi-gcc" --version
    "$DEVKITPPC/bin/powerpc-eabi-gcc" -dumpmachine
    cmake --version
    ninja --version
    sha256sum "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPPC/bin/powerpc-eabi-gcc" "$DEVKITPRO/tools/bin/elf2rpl" "$DEVKITPRO/tools/bin/wuhbtool"
} > "$out/toolchain-inventory.txt"
python3 -B "$root/verify_fixture.py"
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$root/source" \
    -I"$repo/ffmpeg-gate/source" "$root/tests/sps_span_test.c" -o "$build/sps_span_host_test"
"$build/sps_span_host_test"
# Compila il probe soltanto; l'esecuzione HLE sara' separata.
cmake -S "$root" -B "$build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$build" --parallel "$(nproc)"
mapfile -t output_files < "$build/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
elf="${output_files[0]}"
rpx="${output_files[1]}"
wuhb="${output_files[2]}"
python3 "$repo/gate0/verify_artifacts.py" "$elf" "$rpx" "$wuhb" | tee "$out/format-report.txt"
"$DEVKITPPC/bin/powerpc-eabi-readelf" -h -S "$elf" > "$out/elf-readelf.txt"
cp "$rpx" "$out/kodi-wiiu-h264-gate.rpx"
cp "$wuhb" "$out/kodi-wiiu-h264-gate.wuhb"
cp "$build/h264-gate.map" "$out/h264-gate.map"
(cd "$out" && sha256sum kodi-wiiu-h264-gate.rpx kodi-wiiu-h264-gate.wuhb > SHA256SUMS)
printf '%s\n' "$source_sha" > "$out/source-commit.txt"
echo "KODI_WIIU_H264_BUILD_PASS (not native/ASIC execution)"
