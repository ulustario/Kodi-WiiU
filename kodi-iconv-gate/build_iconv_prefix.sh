#!/usr/bin/env bash
# Prefisso target libiconv 1.17: libreria statica, header e licenze soltanto.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
[[ $# == 4 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3" "$4"
work="$(cd "$2" && pwd -P)";prefix="$(cd "$3" && pwd -P)";out="$(cd "$4" && pwd -P)"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}" "${ICONV_CONTAINER_IMAGE:?}"
[[ "$ICONV_CONTAINER_IMAGE" == devkitpro/devkitppc@sha256:f97cca81c09ce3a24ebb34cc3e0eb515a9d0490ae3c8be6f1d8e7f4960f17170 ]]
pin=a3a448d26b8d560a65655dab2cd122994dc4e146
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == "$pin" ]]
[[ "$(git -c safe.directory="$src" -C "$src" hash-object tools/depends/target/libiconv/Makefile)" == b63d6978fb04c01f2476c167ae4d99344e5b5096 ]]
sha=18a09de2d026da4f2d8b858517b0f26d853b21179cf4fa9a41070b2d140030ad9525637dc4f34fc7f27abca8acdc84c6751dfb1d426e78bf92af4040603ced86
grep -Fxq 'VERSION=1.17' "$src/tools/depends/target/libiconv/Makefile"
grep -Fxq "SHA512=$sha" "$src/tools/depends/target/libiconv/Makefile"
cc="$DEVKITPPC/bin/powerpc-eabi-gcc";ar="$DEVKITPPC/bin/powerpc-eabi-ar"
cflags="-O2 -mcpu=750 -mhard-float -meabi -ffunction-sections -fdata-sections"
ldflags="-specs=$DEVKITPRO/wut/share/wut.specs -L$DEVKITPRO/wut/lib"
{
 printf 'source=%s\narchive_sha512=%s\ncontainer=%s\n' "$pin" "$sha" "$ICONV_CONTAINER_IMAGE"
 printf 'host=powerpc-eabi\nstatic=1\nextra_encodings=1\nNLS=0\ncflags=%s\nldflags=%s\n' "$cflags" "$ldflags"
 "$cc" -dumpmachine; "$cc" --version
 sha256sum "$cc" "$ar" "$root/build_iconv_prefix.sh" "$DEVKITPRO/wut/share/wut.specs"
 dkp-pacman -Q devkitPPC wut wut-tools wiiu-cmake devkitppc-newlib
} > "$work/identity.txt"
verify_prefix() {
 cmp "$work/identity.txt" "$prefix/identity.txt" || return 1
 [[ "$(find "$prefix" -type f | wc -l)" == 6 && -z "$(find "$prefix" -type l -print -quit)" ]] || return 1
 [[ "$(awk '{print $2}' "$prefix/installed.sha256" | sort)" == "$(printf '%s\n' COPYING COPYING.LIB identity.txt include/iconv.h lib/libiconv.a | sort)" ]] || return 1
 (cd "$prefix" && sha256sum -c installed.sha256) || return 1
 grep -F '#define _LIBICONV_VERSION 0x0111' "$prefix/include/iconv.h" >/dev/null || return 1
 python3 -B - "$ar" "$prefix/lib/libiconv.a" > "$out/iconv-target-archive-headers.txt" <<'PY'
import subprocess,sys
ar,archive=sys.argv[1:]
members=subprocess.check_output([ar,"t",archive],text=True).splitlines()
assert members and len(members)==len(set(members))
for member in members:
    b=subprocess.check_output([ar,"p",archive,member])
    assert b[:6]==b"\x7fELF\x01\x02" and b[16:20]==b"\x00\x01\x00\x14",member
    print(member,"ELF32 BE PPC ET_REL",len(b))
print("members",len(members))
PY
}
if verify_prefix; then
 echo KODI_WIIU_ICONV_PREFIX_CACHE_VALID
else
 rm -rf "$prefix"/*
 tmp="$(mktemp -d "$work/iconv-source.XXXXXX")";mkdir "$tmp/source"
 curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/libiconv-1.17.tar.gz -o "$tmp/iconv.tar.gz"
 printf '%s  %s\n' "$sha" "$tmp/iconv.tar.gz" | sha512sum -c
 tar -xzf "$tmp/iconv.tar.gz" --strip-components=1 -C "$tmp/source"
 (
  cd "$tmp/source"
  CC="$cc" AR="$ar" RANLIB="$DEVKITPPC/bin/powerpc-eabi-ranlib" CFLAGS="$cflags" LDFLAGS="$ldflags" \
    ./configure --host=powerpc-eabi --build="$(sh build-aux/config.guess)" --prefix="$tmp/install" \
      --disable-shared --enable-static --enable-extra-encodings --disable-nls --enable-cross-guesses=conservative
  # Target upstream per localcharset e sola libreria: non compilare CLI/documentazione.
  make -j"$(nproc)" lib/localcharset.h
  make -C lib -j"$(nproc)" all
  make -C lib install-lib libdir="$tmp/install/lib"
  mkdir -p "$tmp/install/include"
  cp include/iconv.h.inst "$tmp/install/include/iconv.h"
 )
 cp "$tmp/source/config.log" "$out/"
 mkdir -p "$prefix/include" "$prefix/lib"
 cp "$tmp/install/include/iconv.h" "$prefix/include/"
 cp "$tmp/install/lib/libiconv.a" "$prefix/lib/"
 cp "$tmp/source/"{COPYING,COPYING.LIB} "$prefix/"
 cp "$work/identity.txt" "$prefix/identity.txt"
 (cd "$prefix" && sha256sum COPYING COPYING.LIB identity.txt include/iconv.h lib/libiconv.a > installed.sha256)
 verify_prefix
fi
cp "$prefix/"{identity.txt,installed.sha256,COPYING,COPYING.LIB} "$out/"
cp "$src/tools/depends/target/libiconv/Makefile" "$out/libiconv-Kodi-Makefile"
size="$(du -sk "$prefix" | cut -f1)"
echo "KODI_WIIU_ICONV_PREFIX_KIB=$size"
[[ "$size" -le 16384 ]]
if [[ -n "${GITHUB_OUTPUT:-}" ]];then printf 'cache_eligible=true\n' >> "$GITHUB_OUTPUT";fi
echo KODI_WIIU_ICONV_PREFIX_PASS
