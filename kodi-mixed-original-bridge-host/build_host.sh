#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "$0")"&&pwd -P)";repo="$(cd "$root/.."&&pwd -P)"
[[ $# == 4 || $# == 5 ]]||{ echo "Usage: $0 KODI EXACT_MIXED_HOST_WORK WORK OUT [EXACT_ARCHIVES]";exit 2; }
kodi="$(realpath "$1")";mixed="$(realpath "$2")";mkdir -p "$3" "$4";work="$(realpath "$3")";out="$(realpath "$4")"
archives="${5:-}"
# Riutilizzare soltanto work appena prodotto da kodi-mixed-mp4-host/build_host.sh.
printf '%s  %s\n' 945e34840092dc0fd3824eb1af2be79868af2afb4fe13159b19a9bcfc464cc4d53243c13ff065199290e9393ddbf4b1c5c8abccf83a31a31d6c7490e499fd1fc "$mixed/ffmpeg.tar.gz"|sha512sum -c -
for k in H264_DECODER H264_PARSER AAC_DECODER PCM_S16LE_DECODER PCM_S16BE_DECODER MOV_DEMUXER;do grep -Fx "#define CONFIG_$k 1" "$mixed/build/config_components.h";done
for k in NETWORK SWRESAMPLE;do grep -Fx "#define CONFIG_$k 0" "$mixed/build/config.h";done
if grep -Eq '^#define CONFIG_[A-Z0-9_]+_PROTOCOL 1$' "$mixed/build/config_components.h";then exit 1;fi
for k in avformat avcodec avutil;do test -s "$mixed/build/lib$k/lib$k.a";done
sha256sum "$mixed/build/libavformat/libavformat.a" "$mixed/build/libavcodec/libavcodec.a" "$mixed/build/libavutil/libavutil.a" > "$out/host-prefix.sha256"
python3 -B "$repo/kodi-buffer-gate/stage_original.py" "$kodi" "$work/stage"
python3 -B "$repo/kodi-picture-gate/stage_picture.py" "$kodi" "$work/stage"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$kodi" "$work/stage"
python3 -B "$root/stage_mixed.py" "$kodi" "$repo/kodi-mixed-mp4-host" "$repo/kodi-local-playback-gate" "$work/stage"
python3 -B "$repo/kodi-mixed-mp4-host/stage_audio.py" "$repo/kodi-ffaudio-host" "$work/audio-stage"
python3 -B "$repo/kodi-mixed-mp4-gate/generate_native_fixture.py" "$repo" "$work/fixtures"
cp "$work/stage/"*source-proof.txt "$out/"
[[ "$(git -C "$repo" hash-object kodi-xbt-unpack-gate/tests/host_sink.cpp)" == 77dfdfb724068240f004aae48ec714422fb82626 ]]
fetch(){
 local name="$1" hash="$2" target="$3"
 if [[ -n "$archives" ]];then cp "$archives/$name" "$work/$name";else curl -fsSL --retry 2 --max-time 120 --proto '=https' --proto-redir '=https' "https://mirrors.kodi.tv/build-deps/sources/$name" -o "$work/$name";fi
 printf '%s  %s\n' "$hash" "$work/$name"|sha512sum -c
 mkdir -p "$target";tar -xzf "$work/$name" --strip-components=1 -C "$target"
}
fetch fmt-9.1.0.tar.gz a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be "$work/fmt"
fetch spdlog-1.10.0.tar.gz e82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666 "$work/spdlog"
u="$kodi/xbmc";b="$mixed/build";f="$mixed/src"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -Wno-unused-parameter -pthread -ffunction-sections -fdata-sections -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS -DTARGET_POSIX \
 -I"$root/source" -I"$work/stage" -I"$work/audio-stage" -I"$repo/kodi-mixed-mp4-host/source" -I"$work/fixtures" -I"$repo/kodi-local-playback-gate/source" -I"$repo/ffmpeg-gate/source" -I"$u" -I"$u/platform/posix" -I"$u/platform/posix/threads" -I"$u/cores/VideoPlayer/VideoRenderers/VideoShaders" \
 -isystem "$work/fmt/include" -isystem "$work/spdlog/include" -isystem "$b" -isystem "$f" \
 "$work/stage/mixed_original.cpp" "$root/source/original_bridge.cpp" "$root/source/host.cpp" "$work/stage/kodi_picture_original.cpp" "$work/stage/kodi_original_buffer.cpp" "$work/stage/kodi_recursive_mutex.cpp" "$work/stage/kodi_clog_original.cpp" "$work/stage/demux_mem.cpp" "$u/cores/VideoPlayer/DVDDemuxers/DVDDemuxUtils.cpp" "$u/cores/VideoPlayer/VideoRenderers/VideoShaders/ConversionMatrix.cpp" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" \
 "$b/libavformat/libavformat.a" "$b/libavcodec/libavcodec.a" "$b/libavutil/libavutil.a" -lm -Wl,--gc-sections,-Map,"$out/host.map" -o "$work/host-test"
nm -C "$work/host-test" > "$out/host-symbols.txt"
for sym in 'CDVDDemuxUtils::AllocateDemuxPacket(int)' 'CDVDDemuxUtils::StoreSideData(' 'CDVDDemuxUtils::FreeDemuxPacket(' 'CDVDVideoCodecFFmpeg::GetPictureCommon(' 'VideoPicture::CopyRef(' 'CConvertMatrix::GetYuvMat()' 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()';do grep ' T ' "$out/host-symbols.txt"|grep -F "$sym";done
"$work/host-test"|tee "$out/host.log"
python3 -B "$root/verify_host.py" "$out/host.log"
