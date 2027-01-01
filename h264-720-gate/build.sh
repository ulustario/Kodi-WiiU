#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
if [[ $# != 3 ]]; then
    echo "Uso: bash h264-720-gate/build.sh <build-dir> <artifact-dir> <host-fixture-dir>" >&2
    exit 2
fi
mkdir -p "$1" "$2"
build="$(cd "$1" && pwd)"
out="$(cd "$2" && pwd)"
fixture="$(realpath "$3")"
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
printf '%s  %s\n' 9f63784ace29b0fb3353d7983ce4c3b855d93f8d8a1ecf8df3cdfb316036e2f7 "$fixture/fixture_720.h" \
 e7a06f3e1c053f4fcb806041ee0567f7767d61856dbedd683398f552511a8311 "$fixture/fixture.h264" | sha256sum -c
printf '%s  %s\n' 553c9bfced497c74d52940f7a3174477cd8d5a9418a79067dbc0a04b7ff7a068 "$DEVKITPRO/wut/include/h264/decode.h" \
 8e128b714ad33e360f6c2b97e5ad07304917d9581fccf8f8c08f3677b3648a46 "$DEVKITPRO/wut/include/h264/stream.h" | sha256sum -c > "$out/wut-header-proof.txt"
cp "$fixture/fixture-proof.json" "$fixture/host.log" "$out/"
python3 -B "$root/oracle.py" --self-test
# Compila il probe soltanto; l'esecuzione HLE sara' separata.
cmake -S "$root" -B "$build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DFIXTURE_DIR="$fixture" \
    -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$build" --parallel 2 --target kodi-wiiu-h264-720-gate_wuhb
mapfile -t output_files < "$build/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
elf="${output_files[0]}"
rpx="${output_files[1]}"
wuhb="${output_files[2]}"
python3 "$repo/gate0/verify_artifacts.py" "$elf" "$rpx" "$wuhb" | tee "$out/format-report.txt"
"$DEVKITPPC/bin/powerpc-eabi-readelf" -h -S "$elf" > "$out/elf-readelf.txt"
cp "$rpx" "$out/kodi-wiiu-h264-720-gate.rpx"
cp "$wuhb" "$out/kodi-wiiu-h264-720-gate.wuhb"
cp "$build/h264-720-gate.map" "$out/h264-720-gate.map"
"$DEVKITPPC/bin/powerpc-eabi-nm" -C "$elf" > "$out/elf-symbols.txt"
for sym in H264DECMemoryRequirement H264DECCheckMemSegmentation H264DECGetImageSize H264DECInitParam H264DECOpen H264DECSetParam_FPTR_OUTPUT H264DECSetParam_USER_MEMORY H264DECSetParam_OUTPUT_PER_FRAME H264DECBegin H264DECSetBitstream H264DECExecute H264DECEnd H264DECClose DCFlushRange DCInvalidateRange OSLockMutex OSUnlockMutex;do
 grep -F "$sym" "$out/elf-symbols.txt" >/dev/null
done
(cd "$repo" && sha256sum h264-720-gate/source/main.c h264-gate/source/annexb_sps.h > "$out/source-proof.txt")
(cd "$out" && sha256sum kodi-wiiu-h264-720-gate.rpx kodi-wiiu-h264-720-gate.wuhb fixture-proof.json host.log source-proof.txt wut-header-proof.txt elf-symbols.txt > SHA256SUMS)
printf '%s\n' "$source_sha" > "$out/source-commit.txt"
echo "KODI_H264_720_BUILD_PASS (not native/ASIC execution)"
