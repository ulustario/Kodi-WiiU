#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 7 ]] || { echo "Usage: KODI GX2GL CAFE BUILD OUT FONT_PREFIX HOST_ARTIFACT";exit 2; }
kodi="$(realpath "$1")";gx="$(realpath "$2")";cafe="$(realpath "$3")"
mkdir -p "$4" "$5";work="$(realpath "$4")";out="$(realpath "$5")"
prefix="$(realpath "$6")";host="$(realpath "$7")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
export PATH="$DEVKITPPC/bin:$DEVKITPRO/portlibs/wiiu/bin:$DEVKITPRO/portlibs/ppc/bin:$PATH"
for p in "$repo" "$kodi" "$gx" "$cafe";do git config --global --add safe.directory "$p";done
[[ "$(git -C "$repo" rev-parse HEAD)" == "$GITHUB_SHA" ]]
for pair in "$kodi:a3a448d26b8d560a65655dab2cd122994dc4e146" "$gx:25fb14263e510e44e42ee523c5619dbfd0cd866e" "$cafe:fc444366ecf038914385e88dc2cc7903ef058a67";do
 IFS=: read -r p want <<< "$pair";[[ "$(git -C "$p" rev-parse HEAD)" == "$want" ]];git -C "$p" diff --quiet HEAD --
done
python3 -B "$repo/ci/font-shape-cemu/verify_prefix.py" --directory "$prefix"
powerpc-eabi-readelf -h "$prefix/lib/libfreetype.a" "$prefix/lib/libharfbuzz.a" > "$out/font-prefix-archive-headers.txt"
python3 -B "$repo/kodi-font-shape-native/verify_archive_headers.py" "$out/font-prefix-archive-headers.txt"
printf '%s  %s\n' b2fec0e0bf5c2509d1a263ce654394478ef4cef8e0ab96ef501572a31f0d1b81 "$host/diagnostic.ttf" \
 91b8afc43219767a6a58dcb567276fcbb7982cc07a69cc8f1bfd3d1337e6073d "$host/font-host.log" \
 52b83d228a3068b527cc4459fdbfa1cce8b26a38430af7e6b1f8f40bc5f37b1f "$host/source-proof.txt" | sha256sum -c
python3 -B "$repo/kodi-font-shape-gate/oracle.py" "$host/font-host.log"
mkdir -p "$out/content/font" "$out/content/system/shaders/GL/1.5" "$out/licenses"
cp "$host/diagnostic.ttf" "$out/content/font/"
cp "$host/font-host.log" "$out/"
cp "$prefix/identity.txt" "$out/font-prefix-identity.txt";cp "$prefix/installed.sha256" "$out/font-prefix-installed.sha256"
cp -r "$prefix/licenses/." "$out/licenses/"
cp "$kodi/LICENSE.md" "$out/licenses/Kodi-LICENSE.md";cp "$kodi/LICENSES/GPL-2.0-or-later" "$out/licenses/Kodi-GPL-2.0-or-later"
cp "$gx/LICENSE" "$out/licenses/GX2GL-LICENSE"
mkdir -p "$out/licenses/cafeglsl";cp -r "$cafe/licenses/." "$out/licenses/cafeglsl/";cp "$cafe/docs/license.rst" "$out/licenses/cafeglsl/"
python3 -B "$repo/gate-gl/original_shaders.py" "$kodi" "$work/shader-source.hpp" "$out/original-gui-shaders.sha256"
for n in gl_shader_vert_default gl_shader_vert gl_shader_frag_default gl_shader_frag_texture gl_shader_frag_fonts;do
 cp "$kodi/system/shaders/GL/1.5/$n.glsl" "$out/content/system/shaders/GL/1.5/"
done
(cd "$out" && find content -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > content.sha256)
python3 -B "$repo/gate-gl/provider_trace.py" "$cafe" "$gx" "$work/provider-trace.json"
bash "$repo/gate-gl/build_cafeglsl.sh" "$cafe" "$work" "$repo/gate-gl"
export LOG_CONTAINER_IMAGE="${GL_CONTAINER_IMAGE:-local-unverified}"
bash "$repo/kodi-platform-log-gate/build.sh" "$kodi" "$work/log-work" "$work/log-proof"
cp "$work/log-proof/log-deps-identity.txt" "$out/"
cmake -S "$root" -B "$work" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DCMAKE_BUILD_TYPE=Release \
 -DKODI_ROOT="$kodi" -DGX2GL_ROOT="$gx" -DGX2GL_CAFEGLSL_ROOT="$cafe" -DFONT_PREFIX="$prefix"
cmake --build "$work" --target kodi-font-render.rpx --parallel 2
mapfile -t files < "$work/native-files.txt"
[[ "${#files[@]}" == 2 && -f "${files[0]}" && -f "${files[1]}" ]]
cp "${files[1]}" "$out/kodi-font-render.rpx"
cp "$work/font-render.map" "$out/"
powerpc-eabi-readelf -h "${files[0]}" > "$out/elf-format.txt"
powerpc-eabi-nm -C "${files[0]}" > "$out/elf-symbols.txt"
grep -q 'big endian' "$out/elf-format.txt";grep -q PowerPC "$out/elf-format.txt";grep -q ELF32 "$out/elf-format.txt"
for sym in 'CGUIFontTTF::DrawTextInternal(' 'CGUIFontTTF::RenderCharacter(' 'CGUIFontTTF::CacheCharacter(' 'CGUIFontTTF::GetHarfBuzzShapedGlyphs(' 'CGUIFontTTFGL::FirstBegin()' 'CGUIFontTTFGL::LastEnd()' 'CGUIFontTTFGL::CopyCharToTexture(' 'CGUIFontTTFGL::ReallocTexture(' 'CGUIFontCache<' 'FT_Glyph_To_Bitmap' 'hb_shape' 'CGLShader::OnEnabled()' 'CGraphicContext::ClipRect(';do
 grep -F "$sym" "$out/elf-symbols.txt" >/dev/null
done
cp "$work/font-source/"{font-gl-source-proof.txt,font-base-source-proof.txt} "$out/"
cp "$work/"{provider-trace.json,original-graphic-context.sha256,staged-graphic-context.sha256,original-matrix.sha256,staged-matrix.sha256,original-shader-class.sha256,staged-shader-class.sha256,original-real-shader.sha256,staged-real-shader.sha256,original-texture.sha256,staged-texture.sha256} "$out/"
cp "$work/log-source/clog-source-proof.txt" "$out/"
printf '%s\n' "$GITHUB_SHA" > "$out/source-commit.txt"
printf 'kodi=a3a448d26b8d560a65655dab2cd122994dc4e146\ngx2gl=25fb14263e510e44e42ee523c5619dbfd0cd866e\ncafeglsl=fc444366ecf038914385e88dc2cc7903ef058a67\nfont_prefix_identity=6993ced79aefdee986d3c23a504235649a86ca6e8c0c4107cf399675144d6550\nfont_prefix_manifest=3d3ce80b53d92cc72935c79c7987442fbcc15d1611f87dda0c912b4408de7451\n' > "$out/source-pins.txt"
(cd "$out" && find . -type f ! -name SHA256SUMS ! -name build.log -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS)
echo KODI_FONT_RENDER_NATIVE_BUILD_PASS
