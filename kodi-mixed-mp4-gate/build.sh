#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)";repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]] || { echo "Usage: $0 <work-dir> <prefix-dir> <artifact-dir>" >&2;exit 2; }
mkdir -p "$1" "$3";work="$(cd "$1"&&pwd)";out="$(cd "$3"&&pwd)";prefix="$(realpath -m "$2")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
[[ "$prefix" == "$repo/build/ffmixed-prefix" && "$work" != "$prefix" && "$out" != "$prefix" && ! -e "$prefix" ]]
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
printf '%s\n' "$head" > "$out/source-commit.txt"
tar_sha=945e34840092dc0fd3824eb1af2be79868af2afb4fe13159b19a9bcfc464cc4d53243c13ff065199290e9393ddbf4b1c5c8abccf83a31a31d6c7490e499fd1fc
url=https://mirrors.kodi.tv/build-deps/sources/ffmpeg-6.0.1.tar.gz
tool="$DEVKITPPC/bin/powerpc-eabi-"
[[ "$("${tool}gcc" -dumpmachine)" == powerpc-eabi ]]
common=(--disable-everything --enable-decoder=h264,aac,pcm_s16le,pcm_s16be --enable-parser=h264 --enable-demuxer=mov --enable-avformat --enable-avcodec --enable-avutil --disable-protocols --disable-network --disable-programs --disable-doc --disable-debug --disable-autodetect --disable-asm --disable-pthreads --disable-avfilter --disable-swresample --disable-swscale --disable-postproc --disable-avdevice --disable-gpl --disable-nonfree --enable-static --disable-shared --disable-runtime-cpudetect --disable-bzlib --disable-lzma --disable-iconv --disable-zlib)
{
 printf 'source_tar_sha512=%s\ncontainer=%s\nprefix=%s\n' "$tar_sha" "${FFMPEG_CONTAINER_IMAGE:-local-unverified}" "$prefix"
 "${tool}gcc" -dumpmachine; "${tool}gcc" --version
 dkp-pacman -Q devkitPPC wut wut-tools wiiu-cmake devkitppc-newlib
 printf '%s\n' "${common[@]}"
 sha256sum "$root/build.sh" "${tool}gcc" "${tool}ar" "${tool}ld" "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPRO/wut/share/wut.specs" "$DEVKITPRO/wut/share/wut.ld"
} > "$out/ffmpeg-identity.txt"
src="$(mktemp -d "$work/ffmpeg-source.XXXXXX")";mkdir "$src/source" "$src/target"
trap 'if [[ -f "$src/target/ffbuild/config.log" ]];then cp "$src/target/ffbuild/config.log" "$out/target-config.log";fi' EXIT
curl -fL --retry 2 --max-time 120 --proto '=https' --proto-redir '=https' "$url" -o "$src/ffmpeg.tar.gz"
printf '%s  %s\n' "$tar_sha" "$src/ffmpeg.tar.gz"|sha512sum -c -
tar -xzf "$src/ffmpeg.tar.gz" --strip-components=1 -C "$src/source"
python3 -B "$root/generate_native_fixture.py" "$repo" "$work/generated" | tee "$out/fixture-proof.txt"
python3 -B "$repo/kodi-mixed-mp4-host/stage_audio.py" "$repo/kodi-ffaudio-host" "$work/audio-stage" | tee "$out/audio-source-stage.txt"
python3 -B "$root/verify_guest.py" --selftest
sha256sum "$repo/kodi-mixed-mp4-host/source/mixed_decode.cpp" "$repo/kodi-mixed-mp4-host/source/mixed_decode.hpp" "$repo/kodi-mixed-mp4-host/stage_audio.py" "$repo/ffmpeg-gate/source/fixture_h264.h" "$repo/kodi-ffaudio-gate/generate_native_fixture.py" "$root/fixtures.xz.b64" "$root/fixtures.json" "$root/source/main.cpp" "$root/generate_native_fixture.py" "$work/generated/fixture_mixed.hpp" "$work/audio-stage/"*.inc "$work/audio-stage/finite_audio.hpp" "$root/CMakeLists.txt" "$root/verify_guest.py" > "$out/source-proof.txt"
mkdir -p "$prefix"
(
 cd "$src/target"
 "$src/source/configure" "${common[@]}" --prefix="$prefix" --enable-cross-compile --arch=ppc --cpu=750 --target-os=none \
  --cross-prefix="$tool" --pkg-config="$DEVKITPRO/portlibs/wiiu/bin/powerpc-eabi-pkg-config" \
  --extra-cflags="-meabi -mhard-float -D__WIIU__ -I$DEVKITPRO/wut/include" \
  --extra-ldflags="-L$DEVKITPRO/wut/lib -L$DEVKITPRO/portlibs/wiiu/lib -L$DEVKITPRO/portlibs/ppc/lib -specs=$DEVKITPRO/wut/share/wut.specs" \
  --extra-libs="-lwut -lm" --disable-altivec --disable-vsx --disable-power8 --disable-w32threads --disable-os2threads > "$out/target-configure.log" 2>&1
 make -j"$(nproc)" > "$out/target-compile.log" 2>&1
 make install > "$out/target-install.log" 2>&1
)
for key in H264_DECODER H264_PARSER AAC_DECODER PCM_S16LE_DECODER PCM_S16BE_DECODER MOV_DEMUXER;do grep -Fx "#define CONFIG_$key 1" "$src/target/config_components.h";done
for key in NETWORK SWRESAMPLE ARCH_PPC HAVE_ALTIVEC HAVE_VSX;do grep -Fx "#define $key 0" "$src/target/config.h" || grep -Fx "#define CONFIG_$key 0" "$src/target/config.h";done
grep -Fx '#define HAVE_BIGENDIAN 1' "$src/target/config.h"
if grep -Eq '^#define CONFIG_[A-Z0-9_]+_PROTOCOL 1$' "$src/target/config_components.h";then exit 1;fi
for lib in avformat avcodec avutil;do [[ -s "$prefix/lib/lib$lib.a" ]];done
"${tool}readelf" -h "$prefix/lib/libavformat.a" "$prefix/lib/libavcodec.a" "$prefix/lib/libavutil.a" > "$out/target-archive-headers.txt"
awk '/Class:/{n++;if($0 !~ /ELF32/)bad=1}/Data:/{if($0 !~ /big endian/)bad=1}/Machine:/{if($0 !~ /PowerPC/)bad=1}END{exit(n==0||bad)}' "$out/target-archive-headers.txt"
mkdir -p "$prefix/metadata"
cp "$out/ffmpeg-identity.txt" "$prefix/metadata/identity.txt"
cp "$src/target/config.h" "$src/target/config_components.h" "$src/source/COPYING.LGPLv2.1" "$prefix/metadata/"
(cd "$prefix"&&find include lib metadata -type f ! -path metadata/installed.sha256 -print0|LC_ALL=C sort -z|xargs -0 sha256sum)> "$prefix/metadata/installed.sha256"
cp "$prefix/metadata/"{config.h,config_components.h,COPYING.LGPLv2.1,installed.sha256} "$out/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DFFMPEG_PREFIX="$prefix" -DFIXTURE_DIR="$work/generated" -DAUDIO_STAGE="$work/audio-stage" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/files.txt";[[ "${#output_files[@]}" == 2 ]]
elf="${output_files[0]}";rpx="${output_files[1]}"
"${tool}readelf" -h -S "$elf">"$out/elf-readelf.txt"
"${tool}nm" -C "$elf">"$out/elf-nm.txt"
for sym in avformat_open_input av_read_frame avformat_close_input avcodec_find_decoder avcodec_send_packet avcodec_receive_frame avcodec_free_context av_frame_ref av_frame_free av_packet_free avio_alloc_context avio_context_free av_channel_layout_compare;do
 grep -Eq "[[:space:]]T ${sym}$" "$out/elf-nm.txt"||{ echo "Missing native $sym";exit 1; }
done
for sym in ff_h264_decoder ff_aac_decoder ff_pcm_s16le_decoder ff_pcm_s16be_decoder;do
 grep -Eq "[[:space:]][DdRr] ${sym}$" "$out/elf-nm.txt"||{ echo "Missing native decoder $sym";exit 1; }
done
if grep -E '[[:space:]](T|D) (swr_alloc|swr_convert|AXAcquireVoice|GX2DrawDone)$' "$out/elf-nm.txt";then exit 1;fi
grep -F 'kodiwiiu::mixed::decode(' "$out/elf-nm.txt"
python3 - "$elf" "$rpx" <<'PY'
import pathlib,struct,sys
for p,typ in zip(sys.argv[1:],(2,0xfe01)):
 d=pathlib.Path(p).read_bytes()
 if d[:6]!=b'\x7fELF\x01\x02' or struct.unpack_from('>HH',d,16)!=(typ,20):raise SystemExit("not ELF32 BE PPC expected type")
print("KODI_MIXED_NATIVE_FORMAT_PASS")
PY
cp "$rpx" "$out/kodi-wiiu-mixed.rpx";cp "$work/gate/mixed.map" "$out/mixed.map"
(cd "$out"&&sha256sum kodi-wiiu-mixed.rpx>SHA256SUMS)
echo "KODI_MIXED_NATIVE_BUILD_PASS (native execution not tested; prefix not cached)"
