#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 2 ]]
mkdir -p "$1" "$2"
build="$(cd "$1" && pwd -P)"
out="$(cd "$2" && pwd -P)"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
source_sha="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "$(git -c safe.directory="$repo" -C "$repo" rev-parse --show-toplevel)" == "$repo" ]]
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "$GITHUB_WORKSPACE" && pwd -P)" == "$repo" && "$source_sha" == "$GITHUB_SHA" ]]
fi
{
    echo "source=$source_sha"
    "$DEVKITPPC/bin/powerpc-eabi-gcc" --version
    "$DEVKITPPC/bin/powerpc-eabi-gcc" -dumpmachine
    sha256sum "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPPC/bin/powerpc-eabi-gcc" "$DEVKITPRO/tools/bin/elf2rpl"
} > "$out/source.txt"
cmake -S "$root" -B "$build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$build" --parallel "$(nproc)"
for name in control tw twi tw_taken twi_taken; do
    mapfile -t files < "$build/$name-files.txt"
    [[ "${#files[@]}" == 2 ]]
    "$DEVKITPPC/bin/powerpc-eabi-objdump" -d "${files[0]}" > "$out/$name-disasm.txt"
    cp "${files[1]}" "$out/$name.rpx"
done
python3 -B "$root/verify.py" "$out"
(cd "$out" && sha256sum *.rpx > SHA256SUMS)
echo 'KODI_TRAP_PROBE_NATIVE_BUILD_PASS (execution not tested)'
