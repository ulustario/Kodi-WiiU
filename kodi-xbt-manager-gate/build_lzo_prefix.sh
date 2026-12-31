#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Solo archivio statico LZO 2.10 + header e provenienza, non build temporanee.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
archive="$(realpath "$1")"
work="$(realpath -m "$2")"
out="$(realpath -m "$3")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
prefix="$repo/build/kodi-lzo-prefix"
[[ "$work" != "$prefix" && "$out" != "$prefix" ]]
mkdir -p "$work" "$out"
sha=c0f892943208266f9b6543b3ae308fab6284c5c90e627931446fb49b4221a072
printf '%s  %s\n' "$sha" "$archive" | sha256sum -c
tool="$DEVKITPPC/bin/powerpc-eabi-"
export PATH="$DEVKITPPC/bin:$PATH"
[[ "$("${tool}gcc" -dumpmachine)" == powerpc-eabi ]]
flags="-O2 -mcpu=750 -meabi -mhard-float -ffunction-sections -fdata-sections"
cppflags="-DESPRESSO -D__WIIU__ -D__WUT__ -I$DEVKITPRO/wut/include"
ldflags="-L$DEVKITPRO/wut/lib -specs=$DEVKITPRO/wut/share/wut.specs"
identity="$work/identity.txt"
{
 printf 'lzo_source_sha256=%s\ncontainer=%s\ninstall_prefix=%s\n' "$sha" "${LOG_CONTAINER_IMAGE:-local-unverified}" "$prefix"
 printf 'configure=--host=powerpc-eabi --disable-shared --enable-static --disable-asm\n'
 printf 'CFLAGS=%s\nCPPFLAGS=%s\nLDFLAGS=%s\nLIBS=-lwut -lm\n' "$flags" "$cppflags" "$ldflags"
 "${tool}gcc" --version
 dkp-pacman -Q devkitPPC wut wut-tools wiiu-cmake devkitppc-newlib
 sha256sum "$root/build_lzo_prefix.sh" "${tool}gcc" "${tool}gcc-ar" "${tool}gcc-ranlib" "${tool}ld" \
  "$DEVKITPRO/wut/share/wut.specs" "$DEVKITPRO/wut/share/wut.ld"
} > "$identity"
validate(){
 [[ -s "$prefix/lib/liblzo2.a" && -s "$prefix/include/lzo/lzo1x.h" && -s "$prefix/include/lzo/lzoconf.h" &&
    -s "$prefix/metadata/identity.txt" && -s "$prefix/metadata/installed.sha256" && -s "$prefix/metadata/LZO-COPYING" ]] || return 1
 cmp -s "$identity" "$prefix/metadata/identity.txt" || return 1
 # Niente file esterni al minimo prefix. Il manifesto include licenza e identità.
 [[ "$(find "$prefix" -type f ! -path "$prefix/lib/liblzo2.a" ! -path "$prefix/include/lzo/*" ! -path "$prefix/metadata/identity.txt" ! -path "$prefix/metadata/installed.sha256" ! -path "$prefix/metadata/LZO-COPYING" -print -quit)" == "" ]] || return 1
 [[ "$(find "$prefix" -type l -print -quit)" == "" ]] || return 1
 (cd "$prefix" && find . -type f ! -path './metadata/installed.sha256' -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) > "$work/actual-installed.sha256" || return 1
 cmp -s "$prefix/metadata/installed.sha256" "$work/actual-installed.sha256" || return 1
 "${tool}ar" t "$prefix/lib/liblzo2.a" > "$out/lzo-archive-members.txt" || return 1
 [[ "$(wc -l < "$out/lzo-archive-members.txt")" == 67 && "$(LC_ALL=C sort "$out/lzo-archive-members.txt" | uniq -d | wc -l)" == 0 ]] || return 1
 "${tool}readelf" -h "$prefix/lib/liblzo2.a" > "$out/lzo-archive-headers.txt" || return 1
 awk '/Class:/{n++;if($0 !~ /ELF32/)bad=1}/Data:/{d++;if($0 !~ /big endian/)bad=1}
      /Machine:/{m++;if($0 !~ /PowerPC/)bad=1}/Type:/{t++;if($0 !~ /REL/)bad=1}
      END{exit(n!=67||d!=67||m!=67||t!=67||bad)}' "$out/lzo-archive-headers.txt"
}
if validate; then
 echo KODI_LZO_STATIC_PREFIX_CACHE_VALID
else
 if [[ -e "$prefix" ]]; then rejected="$(mktemp -d "$work/rejected-prefix.XXXXXX")";mv "$prefix" "$rejected/prefix";fi
 tmp="$(mktemp -d "$work/lzo-build.XXXXXX")"
 tar -xzf "$archive" -C "$tmp"
 mkdir "$tmp/ppc"
 # Stessi flag e sorgente del gate UnpackFrame già verificato in JIT/interprete.
 (cd "$tmp/ppc" && CC="${tool}gcc" AR="${tool}gcc-ar" RANLIB="${tool}gcc-ranlib" \
   CFLAGS="$flags" CPPFLAGS="$cppflags" LDFLAGS="$ldflags" LIBS="-lwut -lm" \
   "$tmp/lzo-2.10/configure" --build="$(gcc -dumpmachine)" --host=powerpc-eabi \
   --disable-shared --enable-static --disable-asm --prefix="$tmp/install" \
   && make -j"$(nproc)" && make install)
 mkdir -p "$prefix/include" "$prefix/lib" "$prefix/metadata"
 cp -r "$tmp/install/include/lzo" "$prefix/include/"
 cp "$tmp/install/lib/liblzo2.a" "$prefix/lib/"
 cp "$identity" "$prefix/metadata/identity.txt"
 cp "$tmp/lzo-2.10/COPYING" "$prefix/metadata/LZO-COPYING"
 (cd "$prefix" && find . -type f ! -path './metadata/installed.sha256' -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) > "$prefix/metadata/installed.sha256"
 validate || { echo "Prefix LZO nativo non valido" >&2;exit 1; }
 echo KODI_LZO_STATIC_PREFIX_BUILD_VALID
fi
validate
cp "$prefix/metadata/"{identity.txt,installed.sha256,LZO-COPYING} "$out/"
sha256sum "$prefix/lib/liblzo2.a" > "$out/lzo-archive.sha256"
size="$(du -sk "$prefix" | cut -f1)"
echo "KODI_LZO_STATIC_PREFIX_KIB=$size"
# Non salvare più dei pochi MiB necessari.
if (( size<=16384 )) && [[ -n "${GITHUB_OUTPUT:-}" ]];then printf 'lzo_cache_eligible=true\n' >> "$GITHUB_OUTPUT";fi
