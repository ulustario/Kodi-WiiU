#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
[[ $# == 2 ]] || { echo 'Uso: build.sh directory-lavoro directory-artefatti' >&2; exit 2; }
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
mkdir -p "$1" "$2"
work="$(cd "$1" && pwd -P)"; out="$(cd "$2" && pwd -P)"
: "${DEVKITPRO:?DEVKITPRO non configurato}"
cmake -S "$root" -B "$work" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate-files.txt"
[[ ${#output_files[@]} == 2 && -f ${output_files[0]} && -f ${output_files[1]} ]]
"$DEVKITPRO/devkitPPC/bin/powerpc-eabi-nm" --defined-only "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in __syscall_tls_create __syscall_tls_set __syscall_tls_get __syscall_tls_delete; do
 grep -Eq "^[0-9a-fA-F]+ T $symbol$" "$out/linked-symbols.txt"
done
"$DEVKITPRO/devkitPPC/bin/powerpc-eabi-readelf" -h "${output_files[0]}" > "$out/elf-header.txt"
python3 - "${output_files[1]}" <<'PY'
import pathlib,struct,sys
b=pathlib.Path(sys.argv[1]).read_bytes()
assert b[:7]==b'\x7fELF\1\2\1' and struct.unpack_from('>HH',b,16)==(0xfe01,20)
print('KODI_PY_TSS_NATIVE_BUILD_PASS strong_hooks=4 ppc32_be=1')
PY
cp "${output_files[1]}" "$out/kodi-wiiu-python-tss.rpx"
cp "$work/python-tss.map" "$out/"
git -c safe.directory="$(cd "$root/.." && pwd -P)" -C "$root" rev-parse HEAD > "$out/source-commit.txt"
(cd "$out"; sha256sum kodi-wiiu-python-tss.rpx > SHA256SUMS)
