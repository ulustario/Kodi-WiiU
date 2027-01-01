#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
orig="$root/../kodi-font-shape-gate"
[[ $# == 4 ]] || { echo "Uso: $0 KODI WORK OUT HOST_ARTIFACT";exit 2; }
kodi="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")";host="$(realpath "$4")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
export PATH="$DEVKITPPC/bin:$DEVKITPRO/portlibs/wiiu/bin:$DEVKITPRO/portlibs/ppc/bin:$PATH"
[[ -f "$DEVKITPRO/cmake/WiiU.cmake" ]]
[[ "$(git -C "$kodi" rev-parse HEAD)" == a3a448d26b8d560a65655dab2cd122994dc4e146 ]]
mkdir -p "$work/src" "$work/stage" "$work/prefix" "$out/licenses"
ft_sha=a5917edaa45cb9f75786f8a4f9d12fdf07529247e09dfdb6c0cf7feb08f7588bb24f7b5b11425fb47f8fd62fcb426e731c944658f6d5a59ce4458ad5b0a50194
hb_sha=6b8753c0b55d34a1a46a64466b9b0de8bc4748c42b29fa9463616a5f48db08ceb4a80cce416e10861778b98dc96d0638d9dd8d7204e404662154f419f3f61f21
for spec in "tools/depends/target/freetype2/FREETYPE2-VERSION:56ad5f74568d1b7e62112653fcfd362a1ed3cdd2:$ft_sha" "tools/depends/target/harfbuzz/HARFBUZZ-VERSION:c145e1261dd6abc44078b03cc1cbf1783423577e:$hb_sha";do
 IFS=: read -r path blob digest <<< "$spec"
 [[ "$(git -C "$kodi" rev-parse HEAD:"$path")" == "$blob" ]]
 cmp "$kodi/$path" <(git -C "$kodi" show HEAD:"$path")
 grep -Fx "SHA512=$digest" "$kodi/$path"
 cp "$kodi/$path" "$out/"
done
download(){
 local name="$1" digest="$2" url="$3"
 if [[ ! -f "$work/$name" ]];then
  curl --fail --location --retry 2 --max-time 120 "$url" -o "$work/$name.tmp" ||
   curl --fail --location --retry 2 --max-time 120 "https://mirrors.kodi.tv/build-deps/sources/$name" -o "$work/$name.tmp"
  printf '%s  %s\n' "$digest" "$work/$name.tmp" | sha512sum -c
  mv "$work/$name.tmp" "$work/$name"
 fi
 printf '%s  %s\n' "$digest" "$work/$name" | sha512sum -c
 tar -xf "$work/$name" -C "$work/src"
}
download freetype-2.13.2.tar.xz "$ft_sha" https://download.savannah.gnu.org/releases/freetype/freetype-2.13.2.tar.xz
download harfbuzz-8.3.0.tar.xz "$hb_sha" https://github.com/harfbuzz/harfbuzz/releases/download/8.3.0/harfbuzz-8.3.0.tar.xz
ft="$work/src/freetype-2.13.2";hb="$work/src/harfbuzz-8.3.0";prefix="$work/prefix"
cp "$ft/docs/FTL.TXT" "$ft/docs/GPLv2.TXT" "$out/licenses/"
cp "$hb/COPYING" "$out/licenses/HarfBuzz-COPYING"
cmake -S "$ft" -B "$work/ft-build" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib \
 -DBUILD_SHARED_LIBS=OFF -DFT_DISABLE_ZLIB=ON -DFT_DISABLE_BZIP2=ON -DFT_DISABLE_PNG=ON -DFT_DISABLE_HARFBUZZ=ON -DFT_DISABLE_BROTLI=ON
cmake --build "$work/ft-build" --parallel 2
cmake --install "$work/ft-build"
cmake -S "$hb" -B "$work/hb-build" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib \
 -DCMAKE_PREFIX_PATH="$prefix" -DBUILD_SHARED_LIBS=OFF -DHB_HAVE_FREETYPE=ON -DHB_BUILD_SUBSET=OFF -DHB_BUILD_UTILS=OFF \
 -DHB_HAVE_GRAPHITE2=OFF -DHB_HAVE_GLIB=OFF -DHB_HAVE_ICU=OFF -DHB_HAVE_GOBJECT=OFF -DHB_HAVE_INTROSPECTION=OFF \
 -DFREETYPE_LIBRARY_RELEASE="$prefix/lib/libfreetype.a" -DFREETYPE_INCLUDE_DIR_ft2build="$prefix/include/freetype2" -DFREETYPE_INCLUDE_DIR_freetype2="$prefix/include/freetype2"
cmake --build "$work/hb-build" --parallel 2
cmake --install "$work/hb-build"
test -f "$prefix/lib/libfreetype.a" -a -f "$prefix/lib/libharfbuzz.a"
grep -E "^FREETYPE_LIBRARY_RELEASE:(FILEPATH|UNINITIALIZED)=$prefix/lib/libfreetype.a$" "$work/hb-build/CMakeCache.txt" > "$out/ft-link-proof.txt"
# Il font e l'oracolo devono essere i byte del precedente host verificato.
printf '%s  %s\n' b2fec0e0bf5c2509d1a263ce654394478ef4cef8e0ab96ef501572a31f0d1b81 "$host/diagnostic.ttf" \
 91b8afc43219767a6a58dcb567276fcbb7982cc07a69cc8f1bfd3d1337e6073d "$host/font-host.log" \
 52b83d228a3068b527cc4459fdbfa1cce8b26a38430af7e6b1f8f40bc5f37b1f "$host/source-proof.txt" | sha256sum -c
python3 -B "$orig/oracle.py" "$host/font-host.log"
cp "$host/diagnostic.ttf" "$host/font-host.log" "$out/"
python3 -B "$orig/stage.py" "$kodi" "$work/stage"
cmp "$work/stage/source-proof.txt" "$host/source-proof.txt"
cp "$work/stage/source-proof.txt" "$out/"
python3 -B "$root/stage_native.py" "$orig/source/main.cpp" "$host/diagnostic.ttf" "$work/stage"
cp "$work/stage/native-source-proof.txt" "$out/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" \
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
# Archivi minimi installati: non salvare cache finché il guest non è verificato.
mkdir -p "$work/export/include" "$work/export/lib" "$work/export/licenses"
cp -r "$prefix/include/freetype2" "$prefix/include/harfbuzz" "$work/export/include/"
cp "$prefix/lib/libfreetype.a" "$prefix/lib/libharfbuzz.a" "$work/export/lib/"
cp "$out/licenses/"* "$work/export/licenses/"
cp "$orig/FONT-LICENSE.txt" "$work/export/licenses/"
powerpc-eabi-readelf -h "$work/export/lib/libfreetype.a" "$work/export/lib/libharfbuzz.a" > "$out/target-archive-headers.txt"
python3 -B "$root/verify_archive_headers.py" "$out/target-archive-headers.txt"
{
 printf 'configured_container=%s\n' "${FONT_NATIVE_CONTAINER_IMAGE:-local-unverified}"
 printf 'freetype=%s\nharfbuzz=%s\n' "$ft_sha" "$hb_sha"
 printf 'configure=static FT no optional dependencies; HB FreeType interoperability only\n'
 dkp-pacman -Q
 powerpc-eabi-gcc --version
 powerpc-eabi-g++ --version
 cmake --version
 sha256sum "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPPC/bin/powerpc-eabi-gcc" "$DEVKITPPC/bin/powerpc-eabi-g++" "$DEVKITPRO/tools/bin/elf2rpl"
 sha256sum "$root/build.sh" "$root/CMakeLists.txt"
} > "$out/native-prefix-identity.txt"
cp "$out/native-prefix-identity.txt" "$work/export/identity.txt"
(cd "$work/export" && find include lib licenses -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > installed.sha256)
cp "$work/export/installed.sha256" "$out/"
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -czf "$out/native-prefix.tar.gz" -C "$work/export" .
printf '%s\n' "$(git -C "$root/.." rev-parse HEAD)" > "$out/source-commit.txt"
(cd "$out" && sha256sum kodi-font-shape-native.rpx diagnostic.ttf font-host.log source-proof.txt native-source-proof.txt native-prefix.tar.gz installed.sha256 native-prefix-identity.txt target-archive-headers.txt elf-symbols.txt elf-format.txt > SHA256SUMS)
echo "KODI_FONT_NATIVE_BUILD_PASS (guest comparison pending)"
