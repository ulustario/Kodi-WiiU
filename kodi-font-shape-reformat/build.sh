#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)";repo="$(cd "$root/.." && pwd -P)"
[[ $# == 4 ]] || { echo "Uso: $0 KODI WORK OUT BASELINE_NATIVE";exit 2; }
kodi="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")";old="$(realpath "$4")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
export PATH="$DEVKITPPC/bin:$DEVKITPRO/portlibs/wiiu/bin:$DEVKITPRO/portlibs/ppc/bin:$PATH"
head="$(git -C "$repo" rev-parse HEAD)";[[ "$head" == "${GITHUB_SHA:-$head}" ]]
[[ "$(cat "$old/source-commit.txt")" == b841e7beb2c809ef5c90d5f062e015b5ec3dd281 ]]
printf '%s  %s\n' 1dd9e92fad4883cf5b56155dbebf04395646d93e2957ddcda90b3bd1be6c1797 "$old/SHA256SUMS" | sha256sum -c
(cd "$old" && sha256sum -c SHA256SUMS)
# Usa gli stessi archivi installati solo per il replay diagnostico, non cache qualificata.
python3 -B "$repo/ci/font-shape-cemu/verify_prefix.py" --archive "$old/native-prefix.tar.gz" --directory "$work/prefix"
prefix="$work/prefix"
# Identità toolchain/container invariata rispetto alla compilazione originale.
grep -Fx "configured_container=${FONT_NATIVE_CONTAINER_IMAGE:?}" "$old/native-prefix-identity.txt"
for path in "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPPC/bin/powerpc-eabi-gcc" "$DEVKITPPC/bin/powerpc-eabi-g++" "$DEVKITPRO/tools/bin/elf2rpl";do
 line="$(sha256sum "$path")";grep -Fx "$line" "$old/native-prefix-identity.txt"
done
for file in "$old/"*;do
 [[ "$(basename "$file")" == build.log ]] || cp -r "$file" "$out/"
done
mkdir -p "$work/stage"
python3 -B "$repo/kodi-font-shape-gate/stage.py" "$kodi" "$work/stage"
cmp "$work/stage/source-proof.txt" "$old/source-proof.txt"
python3 -B "$root/stage_native.py" "$repo/kodi-font-shape-gate/source/main.cpp" "$old/diagnostic.ttf" "$work/stage"
cp "$work/stage/native-source-proof.txt" "$out/"
cmake -S "$repo/kodi-font-shape-native" -B "$work/gate" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" \
 -DCMAKE_BUILD_TYPE=Release -DFONT_STAGE="$work/stage" -DFONT_PREFIX="$prefix"
cmake --build "$work/gate" --target kodi-font-shape-native.rpx --parallel 2
mapfile -t output_files < "$work/gate/native-files.txt"
[[ "${#output_files[@]}" -eq 2 && -f "${output_files[0]}" && -f "${output_files[1]}" ]]
cp "${output_files[1]}" "$out/kodi-font-shape-native.rpx"
cp "$work/gate/kodi-font-shape-native.map" "$out/"
powerpc-eabi-readelf -h "${output_files[0]}" > "$out/elf-format.txt"
powerpc-eabi-nm -C "${output_files[0]}" > "$out/elf-symbols.txt"
grep -q 'big endian' "$out/elf-format.txt";grep -q 'PowerPC' "$out/elf-format.txt";grep -q 'ELF32' "$out/elf-format.txt"
for sym in 'CGUIFontTTF::GetHarfBuzzShapedGlyphs(' 'CGUITextLayout::AppendToUTF32(' 'FT_Get_Glyph' 'FT_Glyph_To_Bitmap' 'hb_ft_font_create' 'hb_shape';do
 grep -F "$sym" "$out/elf-symbols.txt" >/dev/null
done
printf '%s\n' "$head" > "$out/source-commit.txt"
printf '%s\n' b841e7beb2c809ef5c90d5f062e015b5ec3dd281 > "$out/reused-native-source-commit.txt"
(cd "$out" && sha256sum kodi-font-shape-native.rpx diagnostic.ttf font-host.log source-proof.txt native-source-proof.txt native-prefix.tar.gz installed.sha256 native-prefix-identity.txt target-archive-headers.txt elf-symbols.txt elf-format.txt source-commit.txt reused-native-source-commit.txt > SHA256SUMS)
echo "KODI_FONT_NATIVE_REFORMAT_BUILD_PASS (same installed libraries, guest comparison pending)"
