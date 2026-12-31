#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
[[ $# == 3 ]]
kodi="$(realpath "$1")"
build="$(realpath -m "$2")"
out="$(realpath -m "$3")"
: "${DEVKITPRO:?Impostare DEVKITPRO}"
: "${DEVKITPPC:?Impostare DEVKITPPC}"
export PATH="$DEVKITPPC/bin:$PATH"
mkdir -p "$build" "$out/content/xbt-fixtures"
python3 -B "$root/stage_xbt.py" "$kodi" "$build/kodi-source" "$out"
python3 -B "$root/generate_fixtures.py" "$out/content/xbt-fixtures" > "$out/fixtures.sha256"
(cd "$out/content/xbt-fixtures" && sha256sum --check "$out/fixtures.sha256")
# Stesso codice effettivo e file reali su host, nessun emulatore o stub FS.
"${CXX_FOR_BUILD:-g++}" -std=c++17 -O2 -Wall -Wextra -Werror -DTARGET_POSIX \
 -I"$build/kodi-source" -I"$root/source" \
 "$build/kodi-source/guilib/XBTF.cpp" "$build/kodi-source/guilib/XBTFReader.cpp" \
 "$root/source/reader_probe.cpp" "$root/tests/host_main.cpp" -o "$build/xbt-host-test"
"$build/xbt-host-test" "$out/content/xbt-fixtures" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
# Il flag endianness e' esplicito, non dedotto da alias GCC mancanti.
printf '%s\n' '#include "utils/EndianSwap.h"' | \
 "$DEVKITPPC/bin/powerpc-eabi-g++" -mcpu=750 -meabi -mhard-float -D__WIIU__ -DTARGET_POSIX -DWORDS_BIGENDIAN \
 -I"$build/kodi-source" -dM -E -x c++ - | \
 grep -E '^#define (WORDS_BIGENDIAN|__BYTE_ORDER__|__ORDER_BIG_ENDIAN__|Endian_SwapLE32|Endian_SwapLE64)(\(|[[:space:]]|$)' | tee "$out/endian-preprocessor.txt"
grep -F '#define Endian_SwapLE32(X) Endian_Swap32(X)' "$out/endian-preprocessor.txt"
grep -F '#define Endian_SwapLE64(X) Endian_Swap64(X)' "$out/endian-preprocessor.txt"
cmake -S "$root" -B "$build/native" -G Ninja \
 -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DCMAKE_BUILD_TYPE=Release \
 -DKODI_STAGE="$build/kodi-source"
cmake --build "$build/native"
mapfile -t output_files < "$build/native/gate-files.txt"
[[ "${#output_files[@]}" == 2 && -f "${output_files[0]}" && -f "${output_files[1]}" ]]
cp "${output_files[1]}" "$out/kodi-wiiu-xbt-gate.rpx"
"$DEVKITPPC/bin/powerpc-eabi-nm" -C "${output_files[0]}" | grep -E 'CXBTF(Reader|Base|Frame|File)::|kodi_xbt_probe::Run| (fopen|fread|fseek|ftell|fclose|fstat)' > "$out/linked-xbt-nm.txt"
for symbol in 'CXBTFReader::Open' 'CXBTFReader::Load' 'CXBTFReader::Close' 'CXBTFBase::Get' 'fopen' 'fread' 'fseek'; do
 grep -F "$symbol" "$out/linked-xbt-nm.txt"
done
cp "$kodi/LICENSE.md" "$out/LICENSE.Kodi.md"
cp "$kodi/LICENSES/GPL-2.0-or-later" "$out/LICENSE.GPL-2.0-or-later"
printf '%s\n' "https://github.com/xbmc/xbmc/tree/$(git -C "$kodi" rev-parse HEAD)" \
 "https://github.com/ulustario/Kodi-WiiU/tree/$(git -C "$root" rev-parse HEAD)" > "$out/source-pins.txt"
"$DEVKITPPC/bin/powerpc-eabi-g++" --version > "$out/compiler.txt"
(cd "$out" && sha256sum kodi-wiiu-xbt-gate.rpx > SHA256SUMS)
echo 'KODI_XBT_NATIVE_BUILD_PASS (guest FS non ancora verificato)'
