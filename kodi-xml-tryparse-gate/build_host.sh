#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
python3 -B "$repo/kodi-regex-gate/stage_regex.py" "$src" "$work/staged"
python3 -B "$repo/kodi-charset-static-gate/stage_charset.py" "$src" "$work/staged"
python3 -B "$root/stage_tryparse.py" "$src" "$work/staged"
cp "$work/staged/"{clog-source-proof.txt,regex-source-proof.txt,charset-source-proof.txt,xml-tryparse-source-proof.txt} "$out/"
bash "$repo/kodi-settings-gate/build_xml_prefix.sh" host "$src" "$work/xml-work" "$work/xml-work/install" "$out/"
mkdir -p "$out/iconv"
bash "$repo/kodi-iconv-gate/build_host.sh" "$src" "$work/iconv-work" "$out/iconv"
tmp="$(mktemp -d "$work/host-log-sources.XXXXXX")"
mkdir "$tmp/fmt" "$tmp/spdlog" "$tmp/pcre"
fmt_sha=a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be
spdlog_sha=e82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/fmt-9.1.0.tar.gz -o "$tmp/fmt.tar.gz"
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/spdlog-1.10.0.tar.gz -o "$tmp/spdlog.tar.gz"
printf '%s  %s\n' "$fmt_sha" "$tmp/fmt.tar.gz" "$spdlog_sha" "$tmp/spdlog.tar.gz" | sha512sum -c
tar -xzf "$tmp/fmt.tar.gz" --strip-components=1 -C "$tmp/fmt"
tar -xzf "$tmp/spdlog.tar.gz" --strip-components=1 -C "$tmp/spdlog"
cp "$tmp/fmt/LICENSE.rst" "$out/host-fmt-LICENSE.rst"
cp "$tmp/spdlog/LICENSE" "$out/host-spdlog-LICENSE"
# Riuso sink host autentico già verificato per XBT.
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-xbt-unpack-gate/tests/host_sink.cpp)" == 77dfdfb724068240f004aae48ec714422fb82626 ]]
pcre_sha=91bff52eed4a2dfc3f3bfdc9c672b88e7e2ffcf3c4b121540af8a4ae8c1ce05178430aa6b8000658b9bb7b4252239357250890e20ceb84b79cdfcde05154061a
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/pcre-8.45.tar.bz2 -o "$tmp/pcre.tar.bz2"
printf '%s  %s\n' "$pcre_sha" "$tmp/pcre.tar.bz2" | sha512sum -c
tar -xjf "$tmp/pcre.tar.bz2" --strip-components=1 -C "$tmp/pcre"
cmake -S "$tmp/pcre" -B "$work/pcre-build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$work/pcre-install" \
 -DBUILD_SHARED_LIBS=OFF -DPCRE_BUILD_PCRE8=ON -DPCRE_BUILD_PCRE16=OFF -DPCRE_BUILD_PCRE32=OFF -DPCRE_BUILD_PCRECPP=OFF \
 -DPCRE_NEWLINE=ANYCRLF -DPCRE_NO_RECURSE=ON -DPCRE_MATCH_LIMIT_RECURSION=1500 \
 -DPCRE_SUPPORT_UTF=ON -DPCRE_SUPPORT_UNICODE_PROPERTIES=ON -DPCRE_SUPPORT_JIT=OFF -DPCRE_SUPPORT_PCREGREP_JIT=OFF \
 -DPCRE_SUPPORT_LIBZ=OFF -DPCRE_SUPPORT_LIBBZ2=OFF -DPCRE_BUILD_PCREGREP=OFF -DPCRE_BUILD_TESTS=OFF
cmake --build "$work/pcre-build" --parallel "$(nproc)"
cmake --install "$work/pcre-build"
grep -Fx 'PCRE_SUPPORT_JIT:BOOL=OFF' "$work/pcre-build/CMakeCache.txt"
grep -Fx 'PCRE_SUPPORT_UTF:BOOL=ON' "$work/pcre-build/CMakeCache.txt"
grep -Fx 'PCRE_SUPPORT_UNICODE_PROPERTIES:BOOL=ON' "$work/pcre-build/CMakeCache.txt"
cp "$work/pcre-build/CMakeCache.txt" "$out/pcre-cmake-cache.txt"
cp "$tmp/pcre/LICENCE" "$out/pcre-LICENCE.txt"
cp "$src/tools/depends/target/pcre/PCRE-VERSION" "$out/PCRE-VERSION"
sha256sum "$work/pcre-install/lib/libpcre.a" > "$out/pcre-archive-sha256.txt"
xmlprefix="$work/xml-work/install"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -Wno-unused-parameter -pthread -ffunction-sections -fdata-sections \
 -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS -DTARGET_POSIX \
 -I"$work/staged" -I"$src/xbmc" -I"$src/xbmc/settings/lib" -I"$src/xbmc/utils" -I"$src/xbmc/platform/posix/threads" \
 -isystem "$tmp/fmt/include" -isystem "$tmp/spdlog/include" -isystem "$work/iconv-work/install/include" -isystem "$xmlprefix/include" -isystem "$work/pcre-install/include" \
 "$work/staged/"*.cpp "$root/source/main.cpp" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" \
 "$xmlprefix/lib/libtinyxml.a" "$work/pcre-install/lib/libpcre.a" "$work/iconv-work/install/lib/libiconv.a" -Wl,--gc-sections,-Map,"$out/xml-tryparse-host.map" -o "$work/xml-tryparse-host"
nm -C "$work/xml-tryparse-host" > "$out/xml-tryparse-host-symbols.txt"
if grep -E 'CreateUUID|g_charsetConverter|g_langInfo|CCharsetConverter::CCharsetConverter\(' "$out/xml-tryparse-host-symbols.txt"; then
    echo "UUID non supportato e' stato collegato";exit 1
fi
"$work/xml-tryparse-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
