#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)";out="$(cd "$3" && pwd -P)"
mkdir -p "$work/staged"
python3 -B "$root/stage_extradata.py" "$src" "$work/staged"
cp "$work/staged/extradata-source-proof.txt" "$out/"
[[ "$(git -c safe.directory="$src" -C "$src" hash-object tools/depends/target/ffmpeg/FFMPEG-VERSION)" == f2ba09402e25a7b749eb44dbc132aea1cf59125b ]]
ffsha=945e34840092dc0fd3824eb1af2be79868af2afb4fe13159b19a9bcfc464cc4d53243c13ff065199290e9393ddbf4b1c5c8abccf83a31a31d6c7490e499fd1fc
grep -Fx "SHA512=$ffsha" "$src/tools/depends/target/ffmpeg/FFMPEG-VERSION" >/dev/null
tmp="$(mktemp -d "$work/ffmpeg.XXXXXX")";mkdir "$tmp/source" "$tmp/build"
trap 'if [[ -f "$tmp/build/ffbuild/config.log" ]]; then cp "$tmp/build/ffbuild/config.log" "$out/ffmpeg-config.log"; fi' EXIT
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/ffmpeg-6.0.1.tar.gz -o "$tmp/ffmpeg.tar.gz"
printf '%s  %s\n' "$ffsha" "$tmp/ffmpeg.tar.gz" | sha512sum -c
tar -xzf "$tmp/ffmpeg.tar.gz" --strip-components=1 -C "$tmp/source"
ffprefix="$work/ffmpeg-install"
(
 cd "$tmp/build"
 "$tmp/source/configure" --prefix="$ffprefix" --enable-static --disable-shared --disable-gpl --disable-nonfree --disable-version3 \
  --disable-autodetect --disable-network --disable-programs --disable-doc --disable-debug --disable-runtime-cpudetect \
  --disable-asm --disable-x86asm --disable-pthreads --disable-w32threads --disable-os2threads \
  --disable-bzlib --disable-lzma --disable-iconv --disable-zlib \
  --disable-everything --disable-avformat --disable-avcodec --disable-avfilter --disable-swscale --disable-swresample --disable-postproc --disable-avdevice
 make -j"$(nproc)"
 make install
)
cp "$tmp/build/"{config.h,config_components.h} "$out/"
cp "$tmp/source/COPYING.LGPLv2.1" "$out/"
cp "$src/tools/depends/target/ffmpeg/FFMPEG-VERSION" "$out/"
grep -Fx '#define CONFIG_AVUTIL 1' "$tmp/build/config.h"
grep -Fx '#define CONFIG_NETWORK 0' "$tmp/build/config.h"
sha256sum "$ffprefix/lib/libavutil.a" "$tmp/source/libavcodec/defs.h" > "$out/ffmpeg-host-sha256.txt"
# Header AV_INPUT_BUFFER_PADDING_SIZE dal medesimo archivio esatto; solo libavutil reale collegata.
g++ -std=c++17 -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections \
 -I"$work/staged" -isystem "$ffprefix/include" -isystem "$tmp/source" \
 "$work/staged/kodi_extradata_original.cpp" "$root/source/main.cpp" \
 "$ffprefix/lib/libavutil.a" -lm -pthread -Wl,--gc-sections,-Map,"$out/extradata-host.map" -o "$work/extradata-host"
nm -C "$work/extradata-host" > "$out/extradata-host-symbols.txt"
for symbol in 'FFmpegExtraData::FFmpegExtraData(' 'FFmpegExtraData::operator=(' 'FFmpegExtraData::TakeData()' av_mallocz av_free; do
 grep -F "$symbol" "$out/extradata-host-symbols.txt" >/dev/null
done
"$work/extradata-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
