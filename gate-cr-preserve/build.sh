#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 2 ]]
mkdir -p "$1" "$2"
build="$(cd "$1" && pwd -P)"
out="$(cd "$2" && pwd -P)"
: "${DEVKITPRO:?}"
: "${DEVKITPPC:?}"
source_sha="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "$source_sha" == "$GITHUB_SHA" ]]
printf '%s\n' "$source_sha" > "$out/source-commit.txt"
"$DEVKITPPC/bin/powerpc-eabi-gcc" --version > "$out/toolchain.txt"
sha256sum "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPPC/bin/powerpc-eabi-gcc" "$DEVKITPRO/tools/bin/elf2rpl" >> "$out/toolchain.txt"
cmake -S "$root" -B "$build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$build" --parallel "$(nproc)"
mapfile -t files < "$build/files.txt"
[[ "${#files[@]}" == 2 ]]
"$DEVKITPPC/bin/powerpc-eabi-objdump" -d "${files[0]}" > "$out/disasm.txt"
"$DEVKITPPC/bin/powerpc-eabi-readelf" -h "${files[0]}" > "$out/elf.txt"
cp "${files[1]}" "$out/cr-preserve.rpx"
python3 -B "$root/verify.py" "$out"
(cd "$out" && sha256sum cr-preserve.rpx disasm.txt elf.txt source-commit.txt toolchain.txt > SHA256SUMS)
