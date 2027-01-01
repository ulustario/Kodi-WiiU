#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 1 ]] || { echo "Usage: $0 <empty-work-dir>" >&2;exit 2; }
mkdir -p "$1";work="$(cd "$1"&&pwd)"
test ! -e "$work/src" && test ! -e "$work/build"
curl -fL --retry 2 --max-time 120 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/ffmpeg-6.0.1.tar.gz -o "$work/ffmpeg.tar.gz"
printf '%s  %s\n' 945e34840092dc0fd3824eb1af2be79868af2afb4fe13159b19a9bcfc464cc4d53243c13ff065199290e9393ddbf4b1c5c8abccf83a31a31d6c7490e499fd1fc "$work/ffmpeg.tar.gz" | sha512sum -c -
mkdir "$work/src" "$work/build"
tar -xzf "$work/ffmpeg.tar.gz" --strip-components=1 -C "$work/src"
(
 cd "$work/build"
 "$work/src/configure" --disable-everything --enable-decoder=h264,aac,pcm_s16le,pcm_s16be --enable-parser=h264 --enable-demuxer=mov --enable-avformat --enable-avcodec --enable-avutil --disable-protocols --disable-network --disable-programs --disable-doc --disable-debug --disable-autodetect --disable-asm --disable-pthreads --disable-avfilter --disable-swresample --disable-swscale --disable-postproc --disable-avdevice --disable-gpl --disable-nonfree --enable-static --disable-shared > "$work/config.log" 2>&1
 make -j"$(nproc)" > "$work/build.log" 2>&1
)
for key in CONFIG_H264_DECODER CONFIG_H264_PARSER CONFIG_AAC_DECODER CONFIG_PCM_S16LE_DECODER CONFIG_PCM_S16BE_DECODER CONFIG_MOV_DEMUXER;do
 grep -Fx "#define $key 1" "$work/build/config_components.h"
done
for key in CONFIG_SWRESAMPLE CONFIG_NETWORK;do grep -Fx "#define $key 0" "$work/build/config.h"; done
if grep -Eq '^#define CONFIG_[A-Z0-9_]+_PROTOCOL 1$' "$work/build/config_components.h";then exit 1;fi
ffmpeg -version | sed -n '1p'
python3 -B "$root/stage_audio.py" "$repo/kodi-ffaudio-host" "$work/stage"
python3 -B "$root/generate_fixture.py" "$repo" "$work/fixtures"
# Un solo insieme statico; niente due prefissi FFmpeg o versioni di sistema.
args=(-std=c++17 -Wall -Wextra -Werror -I"$work/src" -I"$work/build" -I"$work/stage" -I"$repo/ffmpeg-gate/source" "$root/source/mixed_decode.cpp" "$root/source/host.cpp" "$work/build/libavformat/libavformat.a" "$work/build/libavcodec/libavcodec.a" "$work/build/libavutil/libavutil.a" -lm)
g++ -O2 "${args[@]}" -o "$work/host-test"
"$work/host-test" "$work/fixtures"
# Solo wrapper C++ strumentato, le librerie FFmpeg rimangono esatte e non strumentate.
g++ -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer "${args[@]}" -o "$work/host-san"
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 "$work/host-san" "$work/fixtures"
