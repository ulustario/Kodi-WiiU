#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
[[ $# == 3 ]] || { echo "Uso: $0 KODI WORK OUT";exit 2; }
kodi="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")"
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
cmake -S "$ft" -B "$work/ft-build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib \
 -DBUILD_SHARED_LIBS=OFF -DFT_DISABLE_ZLIB=ON -DFT_DISABLE_BZIP2=ON -DFT_DISABLE_PNG=ON -DFT_DISABLE_HARFBUZZ=ON -DFT_DISABLE_BROTLI=ON
cmake --build "$work/ft-build" --parallel 2
cmake --install "$work/ft-build"
cmake -S "$hb" -B "$work/hb-build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib \
 -DCMAKE_PREFIX_PATH="$prefix" -DBUILD_SHARED_LIBS=OFF -DHB_HAVE_FREETYPE=ON -DHB_BUILD_SUBSET=OFF -DHB_BUILD_UTILS=OFF \
 -DHB_HAVE_GRAPHITE2=OFF -DHB_HAVE_GLIB=OFF -DHB_HAVE_ICU=OFF -DHB_HAVE_GOBJECT=OFF -DHB_HAVE_INTROSPECTION=OFF \
 -DFREETYPE_LIBRARY_RELEASE="$prefix/lib/libfreetype.a" -DFREETYPE_INCLUDE_DIR_ft2build="$prefix/include/freetype2" -DFREETYPE_INCLUDE_DIR_freetype2="$prefix/include/freetype2"
cmake --build "$work/hb-build" --parallel 2
cmake --install "$work/hb-build"
test -f "$prefix/lib/libfreetype.a" -a -f "$prefix/lib/libharfbuzz.a"
grep -E "^FREETYPE_LIBRARY_RELEASE:(FILEPATH|UNINITIALIZED)=$prefix/lib/libfreetype.a$" "$work/hb-build/CMakeCache.txt" > "$out/ft-link-proof.txt"
python3 -B "$root/stage.py" "$kodi" "$work/stage"
cp "$work/stage/source-proof.txt" "$out/"
python3 -B "$root/generate_font.py" "$out/diagnostic.ttf"
printf '%s  %s\n' b2fec0e0bf5c2509d1a263ce654394478ef4cef8e0ab96ef501572a31f0d1b81 "$out/diagnostic.ttf" | sha256sum -c
g++ -std=c++17 -O2 -Wall -Wextra -Werror -I"$prefix/include" -I"$prefix/include/freetype2" -I"$work/stage" \
 "$root/source/main.cpp" "$work/stage/original_font_shape.cpp" "$prefix/lib/libharfbuzz.a" "$prefix/lib/libfreetype.a" -pthread -lm -o "$work/font-host"
"$work/font-host" "$out/diagnostic.ttf" | tee "$out/font-host.log"
python3 -B "$root/oracle.py" --self-test
python3 -B "$root/oracle.py" "$out/font-host.log"
nm -C "$work/font-host" > "$out/host-symbols.txt"
for sym in 'CGUIFontTTF::GetHarfBuzzShapedGlyphs(' 'CGUITextLayout::AppendToUTF32(' 'FT_Get_Glyph' 'FT_Glyph_To_Bitmap' 'hb_ft_font_create' 'hb_shape';do
 grep -F "$sym" "$out/host-symbols.txt" >/dev/null
done
readelf -h "$work/font-host" > "$out/host-format.txt"
ldd "$work/font-host" > "$out/host-ldd.txt"
if grep -E 'lib(harfbuzz|freetype)\.so' "$out/host-ldd.txt";then exit 1;fi
sha256sum "$prefix/lib/libfreetype.a" "$prefix/lib/libharfbuzz.a" > "$out/static-libraries.sha256"
printf '%s\n' "$(git -C "$root/.." rev-parse HEAD)" > "$out/source-commit.txt"
echo "KODI_FONT_HOST_BUILD_PASS (bounded original shape and real FT raster, no full font renderer)"
