#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
if [[ $# != 2 ]]; then
    echo "Uso: bash gate0/build.sh <build-dir> <artifact-dir>" >&2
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
    printf 'configured_container=%s\n' "${GATE0_CONTAINER_IMAGE:-local-unverified}"
    printf 'source=%s\n' "$source_sha"
    dkp-pacman -Q
    "$DEVKITPPC/bin/powerpc-eabi-gcc" --version
    "$DEVKITPPC/bin/powerpc-eabi-gcc" -dumpmachine
    cmake --version
    ninja --version
    sha256sum "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPPC/bin/powerpc-eabi-gcc" "$DEVKITPRO/tools/bin/elf2rpl" "$DEVKITPRO/tools/bin/wuhbtool"
} > "$out/toolchain-inventory.txt"
# Prima gate logica pura compilato sul runner x64; non è una prova VPAD hardware.
cc -std=c11 -O2 -Wall -Wextra -Werror "$root/tests/touch_state_test.c" -o "$build/touch_host_test"
"$build/touch_host_test"
cmake -S "$root" -B "$build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$build" --parallel "$(nproc)"
mapfile -t output_files < "$build/gate0-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
elf="${output_files[0]}"
rpx="${output_files[1]}"
wuhb="${output_files[2]}"
python3 "$root/verify_artifacts.py" "$elf" "$rpx" "$wuhb" | tee "$out/format-report.txt"
"$DEVKITPPC/bin/powerpc-eabi-readelf" -h -S "$elf" > "$out/elf-readelf.txt"
cp "$rpx" "$out/kodi-wiiu-gate0.rpx"
cp "$wuhb" "$out/kodi-wiiu-gate0.wuhb"
cp "$build/gate0.map" "$out/gate0.map"
(cd "$out" && sha256sum kodi-wiiu-gate0.rpx kodi-wiiu-gate0.wuhb > SHA256SUMS)
echo "KODI_WIIU_GATE0_BUILD_PASS (native execution not tested)"
