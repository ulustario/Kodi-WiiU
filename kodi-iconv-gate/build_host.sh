#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)";out="$(cd "$3" && pwd -P)"
pin=a3a448d26b8d560a65655dab2cd122994dc4e146
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == "$pin" ]]
[[ "$(git -c safe.directory="$src" -C "$src" hash-object tools/depends/target/libiconv/Makefile)" == b63d6978fb04c01f2476c167ae4d99344e5b5096 ]]
sha=18a09de2d026da4f2d8b858517b0f26d853b21179cf4fa9a41070b2d140030ad9525637dc4f34fc7f27abca8acdc84c6751dfb1d426e78bf92af4040603ced86
grep -Fxq 'VERSION=1.17' "$src/tools/depends/target/libiconv/Makefile"
grep -Fxq "SHA512=$sha" "$src/tools/depends/target/libiconv/Makefile"
tmp="$(mktemp -d "$work/iconv-source.XXXXXX")";mkdir "$tmp/source"
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/libiconv-1.17.tar.gz -o "$tmp/iconv.tar.gz"
printf '%s  %s\n' "$sha" "$tmp/iconv.tar.gz" | sha512sum -c
tar -xzf "$tmp/iconv.tar.gz" --strip-components=1 -C "$tmp/source"
prefix="$work/install"
(
 cd "$tmp/source"
 ./configure --prefix="$prefix" --disable-shared --enable-static --enable-extra-encodings --disable-nls
 make -j"$(nproc)"
 make install
)
cp "$tmp/source/"{COPYING,COPYING.LIB,config.log} "$out/"
cp "$src/tools/depends/target/libiconv/Makefile" "$out/libiconv-Kodi-Makefile"
sha256sum "$prefix/lib/libiconv.a" "$prefix/include/iconv.h" > "$out/installed-sha256.txt"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -I"$prefix/include" "$root/source/main.cpp" "$prefix/lib/libiconv.a" -Wl,-Map,"$out/iconv-host.map" -o "$work/iconv-host"
nm -C "$work/iconv-host" > "$out/linked-symbols.txt"
for symbol in libiconv_open libiconv libiconv_close _libiconv_version;do grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null;done
"$work/iconv-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
