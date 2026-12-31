#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd -P)"
[[ $# == 1 ]]
mkdir -p "$1"
work="$(cd "$1" && pwd -P)"
tar_sha=945e34840092dc0fd3824eb1af2be79868af2afb4fe13159b19a9bcfc464cc4d53243c13ff065199290e9393ddbf4b1c5c8abccf83a31a31d6c7490e499fd1fc
url=https://mirrors.kodi.tv/build-deps/sources/ffmpeg-6.0.1.tar.gz
tmp="$(mktemp -d "$work/host-reference.XXXXXX")"
mkdir "$tmp/source" "$tmp/build"
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' "$url" -o "$tmp/ffmpeg.tar.gz"
printf '%s  %s\n' "$tar_sha" "$tmp/ffmpeg.tar.gz" | sha512sum -c -
tar -xzf "$tmp/ffmpeg.tar.gz" --strip-components=1 -C "$tmp/source"
(
  cd "$tmp/build"
  "$tmp/source/configure" --prefix="$tmp/install" --enable-shared --disable-static \
      --disable-all --enable-avutil --enable-postproc --enable-gpl --disable-nonfree --disable-version3 \
      --disable-network --disable-autodetect --disable-asm --disable-runtime-cpudetect \
      --disable-pthreads --disable-doc --disable-programs --disable-debug
  make -j"$(nproc)"
  make install
)
for pair in 'CONFIG_GPL 1' 'CONFIG_POSTPROC 1' 'CONFIG_NETWORK 0' 'CONFIG_NONFREE 0' 'CONFIG_AVCODEC 0'; do
    grep -Fxq "#define $pair" "$tmp/build/config.h"
done
cp "$tmp/build/config.h" "$work/host-config.h"
cp "$tmp/source/"{COPYING.GPLv2,COPYING.LGPLv2.1} "$work/"
lib="$tmp/install/lib/libpostproc.so.57"
[[ -s "$lib" && -s "$tmp/install/lib/libavutil.so.58" ]]
sha256sum "$lib" "$tmp/install/lib/libavutil.so.58"
LD_LIBRARY_PATH="$tmp/install/lib" POSTPROC_HOST_LIB="$lib" POSTPROC_HOST_REQUIRED=57.1.100 \
  python3 -B "$root/tests/host_reference.py"
