#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
python3 -B "$repo/kodi-buffer-gate/stage_original.py" "$src" "$work/staged"
python3 -B "$repo/kodi-picture-gate/stage_picture.py" "$src" "$work/staged"
python3 -B "$repo/kodi-critical-gate/stage_critical.py" "$src" "$work/staged/locks" "$out/critical-source-proof.txt"
python3 -B "$repo/kodi-local-playback-gate/stage_local_playback.py" "$src" "$work/staged" "$out/local-file-source-proof.txt"
cp "$work/staged/"{source-proof.txt,picture-source-proof.txt,LICENSE.LGPL-2.1-or-later} "$out/"
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-local-playback-gate/source/local_playback.h)" == 4a7a88822dc80fa529f2cfb696c7d7caff2698fa ]]
python3 -B "$root/generate_fixtures.py" "$repo/ffcodec-mp4-gate/source/fixture_mp4.h" "$work/fixtures"
g++ -std=c++17 -O2 -Wall -Wextra -Werror "$root/tests/packet_bounds_host.cpp" -o "$work/packet-bounds-host"
"$work/packet-bounds-host" | tee "$out/packet-bounds-host.log"
grep -Fx 'KODI_PACKET_BOUNDS_ORACLE_PASS checks=101066' "$out/packet-bounds-host.log"
(cd "$root" && sha256sum source/packet_bounds.h tests/packet_bounds_vectors.h > "$out/packet-bounds-source-proof.txt")
# Exact upstream FFmpeg6.0.1, no network/protocols or hardware decoder.
[[ "$(git -c safe.directory="$src" -C "$src" hash-object tools/depends/target/ffmpeg/FFMPEG-VERSION)" == f2ba09402e25a7b749eb44dbc132aea1cf59125b ]]
tmp="$(mktemp -d "$work/ffmpeg.XXXXXX")";mkdir "$tmp/source" "$tmp/build"
ffsha=945e34840092dc0fd3824eb1af2be79868af2afb4fe13159b19a9bcfc464cc4d53243c13ff065199290e9393ddbf4b1c5c8abccf83a31a31d6c7490e499fd1fc
grep -Fx "SHA512=$ffsha" "$src/tools/depends/target/ffmpeg/FFMPEG-VERSION" >/dev/null
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/ffmpeg-6.0.1.tar.gz -o "$tmp/ffmpeg.tar.gz"
printf '%s  %s\n' "$ffsha" "$tmp/ffmpeg.tar.gz" | sha512sum -c
tar -xzf "$tmp/ffmpeg.tar.gz" --strip-components=1 -C "$tmp/source"
trap 'if [[ -f "$tmp/build/ffbuild/config.log" ]]; then cp "$tmp/build/ffbuild/config.log" "$out/ffmpeg-config.log"; fi' EXIT
prefix="$work/ffmpeg-install"
(
 cd "$tmp/build"
 "$tmp/source/configure" --prefix="$prefix" --enable-static --disable-shared --disable-gpl --disable-nonfree --disable-version3 \
  --disable-autodetect --disable-network --disable-programs --disable-doc --disable-debug --disable-runtime-cpudetect \
  --disable-asm --disable-x86asm --disable-pthreads --disable-w32threads --disable-os2threads \
  --disable-bzlib --disable-lzma --disable-iconv --disable-zlib \
  --disable-everything --enable-decoder=h264 --enable-parser=h264 --enable-bsf=h264_mp4toannexb \
  --enable-avformat --enable-demuxer=mov --disable-protocols --disable-avfilter --disable-swresample --disable-swscale --disable-postproc --disable-avdevice
 make -j"$(nproc)"
 make install
)
cp "$tmp/build/"{config.h,config_components.h} "$out/"
cp "$tmp/source/COPYING.LGPLv2.1" "$out/"
cp "$src/tools/depends/target/ffmpeg/FFMPEG-VERSION" "$out/"
for flag in 'CONFIG_H264_DECODER 1' 'CONFIG_MOV_DEMUXER 1' 'CONFIG_NETWORK 0';do grep -Fx "#define $flag" "$tmp/build/config_components.h" "$tmp/build/config.h" >/dev/null;done
if grep -E '^#define CONFIG_.*_PROTOCOL 1$' "$tmp/build/config_components.h";then exit 1;fi
sha256sum "$prefix/lib/"lib{avformat,avcodec,avutil}.a > "$out/ffmpeg-host-sha256.txt"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -Wno-unused-parameter -DTARGET_POSIX -pthread -ffunction-sections -fdata-sections \
 -I"$work/staged/locks" -I"$work/staged" -I"$src/xbmc" -I"$repo/kodi-local-playback-gate/source" -I"$repo/ffmpeg-gate/source" -isystem "$prefix/include" \
 "$root/source/main.cpp" "$root/source/local_file_playback.cpp" "$work/staged/kodi_original_buffer.cpp" "$work/staged/kodi_picture_original.cpp" "$work/staged/ConversionMatrix.cpp" "$work/staged/locks/platform/posix/threads/RecursiveMutex.cpp" \
 "$prefix/lib/libavformat.a" "$prefix/lib/libavcodec.a" "$prefix/lib/libavutil.a" -lm -Wl,--gc-sections,-Map,"$out/host.map" -o "$work/local-file-host"
nm -C "$work/local-file-host" > "$out/linked-symbols.txt"
for sym in 'kodi_local_file_playback::PlayHostDirectoryFile(' 'CDVDVideoCodecFFmpeg::GetPictureCommon(' 'VideoPicture::CopyRef(' 'CConvertMatrix::GetYuvMat()' avcodec_send_packet avcodec_receive_frame avformat_open_input avio_alloc_context av_frame_move_ref 'fopen' 'fread' 'fseek' 'fstat' 'fclose';do grep -F "$sym" "$out/linked-symbols.txt" >/dev/null;done
if grep -E 'CreateUUID|CSettingsComponent|GetAdvancedSettings|http_open|tcp_open' "$out/linked-symbols.txt";then echo 'Non supported path linked';exit 1;fi
timeout 30 "$work/local-file-host" "$work/fixtures" 2>&1 | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
cp "$src/LICENSE.md" "$out/LICENSE.Kodi.md"
cp "$src/LICENSES/GPL-2.0-or-later" "$out/LICENSE.GPL-2.0-or-later"
