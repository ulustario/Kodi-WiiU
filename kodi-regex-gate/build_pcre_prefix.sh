#!/usr/bin/env bash
# PCRE 8.45 esatto, prefisso PPC minimo: no JIT, no documentazione binaria nella cache.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
[[ $# == 4 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3" "$4"
work="$(cd "$2" && pwd -P)"
prefix="$(cd "$3" && pwd -P)"
out="$(cd "$4" && pwd -P)"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}" "${PCRE_CONTAINER_IMAGE:?}"
[[ "$PCRE_CONTAINER_IMAGE" == devkitpro/devkitppc@sha256:f97cca81c09ce3a24ebb34cc3e0eb515a9d0490ae3c8be6f1d8e7f4960f17170 ]]
pcre_sha=91bff52eed4a2dfc3f3bfdc9c672b88e7e2ffcf3c4b121540af8a4ae8c1ce05178430aa6b8000658b9bb7b4252239357250890e20ceb84b79cdfcde05154061a
grep -Fxq 'VERSION=8.45' "$src/tools/depends/target/pcre/PCRE-VERSION"
grep -Fxq "SHA512=$pcre_sha" "$src/tools/depends/target/pcre/PCRE-VERSION"
cc="$DEVKITPPC/bin/powerpc-eabi-gcc";ar="$DEVKITPPC/bin/powerpc-eabi-ar"
{
 printf 'source=a3a448d26b8d560a65655dab2cd122994dc4e146\narchive_sha512=%s\ncontainer=%s\n' "$pcre_sha" "$PCRE_CONTAINER_IMAGE"
 printf 'PCRE_BUILD_PCRE8=ON\nPCRE_SUPPORT_UTF=ON\nPCRE_SUPPORT_UNICODE_PROPERTIES=ON\nPCRE_SUPPORT_JIT=OFF\nPCRE_NO_RECURSE=ON\nPCRE_MATCH_LIMIT_RECURSION=1500\nPCRE_NEWLINE=ANYCRLF\n'
 "$cc" -dumpmachine; "$cc" --version
 sha256sum "$cc" "$ar" "$root/build_pcre_prefix.sh" "$DEVKITPRO/cmake/WiiU.cmake"
 dkp-pacman -Q devkitPPC wut wut-tools wiiu-cmake devkitppc-newlib
} > "$work/identity.txt"
verify_prefix() {
 cmp "$work/identity.txt" "$prefix/identity.txt" || return 1
 [[ "$(find "$prefix" -type f | wc -l)" == 5 && -z "$(find "$prefix" -type l -print -quit)" ]] || return 1
 [[ "$(awk '{print $2}' "$prefix/installed.sha256" | sort)" == "$(printf '%s\n' LICENCE identity.txt include/pcre.h lib/libpcre.a | sort)" ]] || return 1
 (cd "$prefix" && sha256sum -c installed.sha256) || return 1
 python3 -B - "$ar" "$prefix/lib/libpcre.a" > "$out/pcre-target-archive-headers.txt" <<'PY'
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
 echo KODI_WIIU_PCRE_PREFIX_CACHE_VALID
else
 rm -rf "$prefix"/*
 tmp="$(mktemp -d "$work/pcre-source.XXXXXX")"
 mkdir "$tmp/source"
 curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/pcre-8.45.tar.bz2 -o "$tmp/pcre.tar.bz2"
 printf '%s  %s\n' "$pcre_sha" "$tmp/pcre.tar.bz2" | sha512sum -c
 tar -xjf "$tmp/pcre.tar.bz2" --strip-components=1 -C "$tmp/source"
 cmake -S "$tmp/source" -B "$tmp/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$tmp/install" \
   -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DBUILD_SHARED_LIBS=OFF \
   -DPCRE_BUILD_PCRE8=ON -DPCRE_BUILD_PCRE16=OFF -DPCRE_BUILD_PCRE32=OFF -DPCRE_BUILD_PCRECPP=OFF \
   -DPCRE_NEWLINE=ANYCRLF -DPCRE_NO_RECURSE=ON -DPCRE_MATCH_LIMIT_RECURSION=1500 \
   -DPCRE_SUPPORT_UTF=ON -DPCRE_SUPPORT_UNICODE_PROPERTIES=ON -DPCRE_SUPPORT_JIT=OFF -DPCRE_SUPPORT_PCREGREP_JIT=OFF \
   -DPCRE_SUPPORT_LIBZ=OFF -DPCRE_SUPPORT_LIBBZ2=OFF -DPCRE_BUILD_PCREGREP=OFF -DPCRE_BUILD_TESTS=OFF
 cmake --build "$tmp/build" --parallel "$(nproc)"
 cmake --install "$tmp/build"
 grep -Fx 'PCRE_SUPPORT_JIT:BOOL=OFF' "$tmp/build/CMakeCache.txt"
 grep -Fx 'PCRE_SUPPORT_UTF:BOOL=ON' "$tmp/build/CMakeCache.txt"
 grep -Fx 'PCRE_SUPPORT_UNICODE_PROPERTIES:BOOL=ON' "$tmp/build/CMakeCache.txt"
 cp "$tmp/build/CMakeCache.txt" "$out/pcre-cmake-cache.txt"
 mkdir -p "$prefix/include" "$prefix/lib"
 cp "$tmp/install/include/pcre.h" "$prefix/include/"
 cp "$tmp/install/lib/libpcre.a" "$prefix/lib/"
 cp "$tmp/source/LICENCE" "$prefix/LICENCE"
 cp "$work/identity.txt" "$prefix/identity.txt"
 (cd "$prefix" && sha256sum include/pcre.h lib/libpcre.a LICENCE identity.txt > installed.sha256)
 verify_prefix
fi
cp "$prefix/"{identity.txt,installed.sha256,LICENCE} "$out/"
cp "$src/tools/depends/target/pcre/PCRE-VERSION" "$out/"
size="$(du -sk "$prefix" | cut -f1)"
echo "KODI_WIIU_PCRE_PREFIX_KIB=$size"
[[ "$size" -le 16384 ]]
if [[ -n "${GITHUB_OUTPUT:-}" ]];then printf 'cache_eligible=true\n' >> "$GITHUB_OUTPUT";fi
echo KODI_WIIU_PCRE_PREFIX_PASS
