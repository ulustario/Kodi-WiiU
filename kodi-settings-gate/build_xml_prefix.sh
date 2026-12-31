#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 5 ]]
mode="$1"; src="$(cd "$2" && pwd -P)"
mkdir -p "$3" "$5"
work="$(cd "$3" && pwd -P)"
prefix="$(realpath -m "$4")"
out="$(cd "$5" && pwd -P)"
[[ "$work" != "$prefix" && "$out" != "$prefix" ]]
pin=a3a448d26b8d560a65655dab2cd122994dc4e146
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == "$pin" ]]
xml1_sha=01b5c564c29f151b076ff47211404e3b203d9d12071054c11c0eca84f2bba7c3fe90936d6580f6045ea9c204435f8b19e77e56ad5fae05241d311222b898eacf
xml2_sha=9c5ce8131984690df302ca3e32314573b137180ed522c92fd631692979c942372a28f697fdb3d5e56bcf2d3dc596262b724d088153f3e1d721c9536f2a883367
grep -Fxq "SHA512=$xml1_sha" "$src/tools/depends/target/tinyxml/Makefile"
grep -Fxq "SHA512=$xml2_sha" "$src/tools/depends/target/tinyxml2/TINYXML2-VERSION"
if [[ "$mode" == wiiu ]]; then
    : "${DEVKITPRO:?DEVKITPRO non definito}" "${DEVKITPPC:?DEVKITPPC non definito}"
    [[ "$prefix" == "$repo/build/kodi-settings-xml-prefix" ]]
    tool="$DEVKITPPC/bin/powerpc-eabi-"
    flags=(-mcpu=750 -meabi -mhard-float -DESPRESSO -D__WIIU__ -D__WUT__)
    [[ "$("${tool}g++" -dumpmachine)" == powerpc-eabi ]]
elif [[ "$mode" == host ]]; then
    [[ "$prefix" == "$work/install" ]]
    tool=""
    flags=()
else exit 2
fi
identity="$work/xml-identity.txt"
{
    printf 'source=%s\nxml1_sha512=%s\nxml2_sha512=%s\nmode=%s\nprefix=%s\n' "$pin" "$xml1_sha" "$xml2_sha" "$mode" "$prefix"
    printf 'declared_container=%s\n' "${SETTINGS_CONTAINER_IMAGE:-host}"
    "${tool}g++" -dumpmachine
    "${tool}g++" --version
    sha256sum "$root/build_xml_prefix.sh" "$(command -v "${tool}g++")" "$(command -v "${tool}ar")"
    if [[ "$mode" == wiiu ]]; then
        dkp-pacman -Q devkitPPC wut wut-tools wiiu-cmake devkitppc-newlib
    fi
} > "$identity"
cp "$identity" "$out/"
validate() {
    [[ -s "$prefix/lib/libtinyxml.a" && -s "$prefix/lib/libtinyxml2.a" &&
       -s "$prefix/include/tinyxml.h" && -s "$prefix/include/tinystr.h" &&
       -s "$prefix/include/tinyxml2.h" && -s "$prefix/metadata/installed.sha256" ]] || return 1
    cmp -s "$identity" "$prefix/metadata/identity.txt" || return 1
    (cd "$prefix" && find . -type f ! -path './metadata/installed.sha256' -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) > "$work/actual-installed.sha256" || return 1
    cmp -s "$work/actual-installed.sha256" "$prefix/metadata/installed.sha256" || return 1
    "${tool}readelf" -h "$prefix/lib/libtinyxml.a" "$prefix/lib/libtinyxml2.a" > "$out/xml-archive-headers.txt" || return 1
    if [[ "$mode" == wiiu ]]; then
        awk '/Class:/{n++; if($0 !~ /ELF32/)bad=1}
             /Data:/{if($0 !~ /big endian/)bad=1}
             /Machine:/{if($0 !~ /PowerPC/)bad=1}
             END{exit(n==0||bad)}' "$out/xml-archive-headers.txt" || return 1
    fi
}
if validate; then
    echo "KODI_WIIU_SETTINGS_XML_PREFIX_REUSE"
else
    if [[ -e "$prefix" ]]; then
        reject="$(mktemp -d "$work/rejected-prefix.XXXXXX")"; mv "$prefix" "$reject/prefix"
    fi
    mkdir -p "$prefix/include" "$prefix/lib" "$prefix/metadata"
    tmp="$(mktemp -d "$work/xml-source.XXXXXX")"
    mkdir "$tmp/xml1" "$tmp/xml2" "$tmp/obj"
    curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/tinyxml-2.6.2_2.tar.gz -o "$tmp/xml1.tar.gz"
    curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/tinyxml2-9.0.0.tar.gz -o "$tmp/xml2.tar.gz"
    printf '%s  %s\n' "$xml1_sha" "$tmp/xml1.tar.gz" "$xml2_sha" "$tmp/xml2.tar.gz" | sha512sum -c
    tar -xzf "$tmp/xml1.tar.gz" --strip-components=1 -C "$tmp/xml1"
    tar -xzf "$tmp/xml2.tar.gz" --strip-components=1 -C "$tmp/xml2"
    objs=()
    for f in tinystr tinyxml tinyxmlerror tinyxmlparser; do
        "${tool}g++" "${flags[@]}" -std=c++17 -O2 -ffunction-sections -fdata-sections -DTIXML_USE_STL -I"$tmp/xml1/include" -c "$tmp/xml1/src/$f.cpp" -o "$tmp/obj/$f.o"
        objs+=("$tmp/obj/$f.o")
    done
    "${tool}ar" crs "$prefix/lib/libtinyxml.a" "${objs[@]}"
    "${tool}g++" "${flags[@]}" -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$tmp/xml2" -c "$tmp/xml2/tinyxml2.cpp" -o "$tmp/obj/tinyxml2.o"
    "${tool}ar" crs "$prefix/lib/libtinyxml2.a" "$tmp/obj/tinyxml2.o"
    cp "$tmp/xml1/include/"{tinyxml.h,tinystr.h} "$tmp/xml2/tinyxml2.h" "$prefix/include/"
    # TinyXML1 porta il testo licenza Zlib nell'header originale; niente header senza notice.
    sed -n '1,/^\*\/$/p' "$tmp/xml1/include/tinyxml.h" > "$prefix/metadata/tinyxml-LICENSE.txt"
    cp "$tmp/xml2/LICENSE.txt" "$prefix/metadata/tinyxml2-LICENSE.txt"
    cp "$identity" "$prefix/metadata/identity.txt"
    (cd "$prefix" && find . -type f ! -path './metadata/installed.sha256' -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) > "$prefix/metadata/installed.sha256"
    validate || { echo "Prefix XML non verificato";exit 1; }
fi
validate
cp "$prefix/metadata/"{installed.sha256,tinyxml-LICENSE.txt,tinyxml2-LICENSE.txt} "$out/"
size="$(du -sk "$prefix" | cut -f1)"
echo "KODI_WIIU_SETTINGS_XML_PREFIX_KIB=$size"
if [[ "$mode" == wiiu && -n "${GITHUB_OUTPUT:-}" ]] && ((size<=32768)); then
    printf 'cache_eligible=true\n' >> "$GITHUB_OUTPUT"
fi
echo "KODI_WIIU_SETTINGS_XML_PREFIX_PASS"
