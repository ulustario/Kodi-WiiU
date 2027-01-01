#!/usr/bin/env bash
# Target prefix independent of the verified video/H264 prefixes.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)";repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]] || { echo "Usage: $0 <work-dir> <prefix-dir> <artifact-dir>" >&2; exit 2; }
mkdir -p "$1" "$3";work="$(cd "$1"&&pwd)";out="$(cd "$3"&&pwd)";prefix="$(realpath -m "$2")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
[[ "$prefix" == "$repo/build/ffaudio-prefix" && "$work" != "$prefix" && "$out" != "$prefix" ]]
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
printf '%s\n' "$head" > "$out/source-commit.txt"
tar_sha=945e34840092dc0fd3824eb1af2be79868af2afb4fe13159b19a9bcfc464cc4d53243c13ff065199290e9393ddbf4b1c5c8abccf83a31a31d6c7490e499fd1fc
url=https://mirrors.kodi.tv/build-deps/sources/ffmpeg-6.0.1.tar.gz
tool="$DEVKITPPC/bin/powerpc-eabi-"
[[ "$("${tool}gcc" -dumpmachine)" == powerpc-eabi ]]
common=(--disable-everything --enable-decoder=aac,pcm_s16le,pcm_s16be --enable-demuxer=mov --enable-avformat --enable-avcodec --enable-avutil --disable-protocols --disable-network --disable-programs --disable-doc --disable-debug --disable-autodetect --disable-asm --disable-pthreads --disable-avfilter --disable-swresample --disable-swscale --disable-postproc --disable-avdevice --disable-gpl --disable-nonfree --enable-static --disable-shared --disable-runtime-cpudetect --disable-bzlib --disable-lzma --disable-iconv --disable-zlib)
{
 printf 'source_tar_sha512=%s\ncontainer=%s\nprefix=%s\n' "$tar_sha" "${FFMPEG_CONTAINER_IMAGE:-local-unverified}" "$prefix"
 "${tool}gcc" -dumpmachine; "${tool}gcc" --version
 dkp-pacman -Q devkitPPC wut wut-tools wiiu-cmake devkitppc-newlib
 printf '%s\n' "${common[@]}"
 sha256sum "$root/build.sh" "${tool}gcc" "${tool}ar" "${tool}ld" "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPRO/wut/share/wut.specs" "$DEVKITPRO/wut/share/wut.ld"
} > "$work/identity.txt"
cp "$work/identity.txt" "$out/ffmpeg-identity.txt"
require_define(){ grep -Fxq "#define $2 $3" "$1"; }
validate_config(){
 local dir="$1" endian="$2"
 for key in AAC_DECODER PCM_S16LE_DECODER PCM_S16BE_DECODER MOV_DEMUXER;do require_define "$dir/config_components.h" "CONFIG_$key" 1||return 1;done
 for key in NETWORK SWRESAMPLE;do require_define "$dir/config.h" "CONFIG_$key" 0||return 1;done
 require_define "$dir/config.h" HAVE_BIGENDIAN "$endian"||return 1
 if grep -Eq '^#define CONFIG_[A-Z0-9_]+_PROTOCOL 1$' "$dir/config_components.h";then return 1;fi
}
validate_prefix(){
 [[ -s "$prefix/lib/libavformat.a" && -s "$prefix/lib/libavcodec.a" && -s "$prefix/lib/libavutil.a" && -s "$prefix/metadata/installed.sha256" ]]||return 1
 cmp -s "$work/identity.txt" "$prefix/metadata/identity.txt"||return 1
 (cd "$prefix"&&find include lib metadata -type f ! -path metadata/installed.sha256 -print0|LC_ALL=C sort -z|xargs -0 sha256sum) > "$work/actual-installed.sha256"||return 1
 cmp -s "$work/actual-installed.sha256" "$prefix/metadata/installed.sha256"||return 1
 validate_config "$prefix/metadata" 1||return 1
 require_define "$prefix/metadata/config.h" ARCH_PPC 0||return 1
 require_define "$prefix/metadata/config.h" HAVE_ALTIVEC 0||return 1
 require_define "$prefix/metadata/config.h" HAVE_VSX 0||return 1
 "${tool}readelf" -h "$prefix/lib/libavformat.a" "$prefix/lib/libavcodec.a" "$prefix/lib/libavutil.a" > "$out/target-archive-headers.txt"||return 1
 awk '/Class:/{n++;if($0 !~ /ELF32/)bad=1}/Data:/{if($0 !~ /big endian/)bad=1}/Machine:/{if($0 !~ /PowerPC/)bad=1}END{exit(n==0||bad)}' "$out/target-archive-headers.txt"
}
# Download once; host reuses exact same source, not a system lib.
src="$(mktemp -d "$work/ffmpeg-source.XXXXXX")";mkdir "$src/source" "$src/host" "$src/target"
trap 'for a in host target;do if [[ -f "$src/$a/ffbuild/config.log" ]];then cp "$src/$a/ffbuild/config.log" "$out/$a-config.log";fi;done' EXIT
curl -fL --retry 2 --max-time 120 --proto '=https' --proto-redir '=https' "$url" -o "$src/ffmpeg.tar.gz"
printf '%s  %s\n' "$tar_sha" "$src/ffmpeg.tar.gz"|sha512sum -c -
tar -xzf "$src/ffmpeg.tar.gz" --strip-components=1 -C "$src/source"
python3 -B "$root/generate_native_fixture.py" --out "$work/generated/fixture_audio.hpp" | tee "$out/fixture-proof.txt"
python3 -B "$root/verify_guest.py" --selftest
{
 sha256sum "$repo/kodi-ffaudio-host/finite_audio.cpp" "$repo/kodi-ffaudio-host/finite_audio.hpp" "$root/source/main.cpp" "$root/generate_native_fixture.py" "$work/generated/fixture_audio.hpp" "$root/CMakeLists.txt" "$root/verify_guest.py"
} > "$out/source-proof.txt"
(
 cd "$src/host"
 "$src/source/configure" "${common[@]}" > "$out/host-configure.log" 2>&1
 make -j"$(nproc)" > "$out/host-compile.log" 2>&1
)
validate_config "$src/host" 0
g++ -std=c++17 -DKODI_FFAUDIO_HOST -O2 -Wall -Wextra -Werror -I"$repo/kodi-ffaudio-host" -I"$work/generated" -I"$src/source" -I"$src/host" "$root/source/main.cpp" "$repo/kodi-ffaudio-host/finite_audio.cpp" "$src/host/libavformat/libavformat.a" "$src/host/libavcodec/libavcodec.a" "$src/host/libavutil/libavutil.a" -lm -o "$work/host-test"
"$work/host-test" | tee "$out/host.log"
python3 -B "$root/verify_guest.py" --log "$out/host.log"
if validate_prefix;then
 echo "KODI_FFAUDIO_LIBRARY_CACHE_VALID"
else
 if [[ -e "$prefix" ]];then rejected="$(mktemp -d "$work/rejected-prefix.XXXXXX")";mv "$prefix" "$rejected/prefix";fi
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
 mkdir -p "$prefix/metadata"
 cp "$work/identity.txt" "$prefix/metadata/identity.txt"
 cp "$src/target/config.h" "$src/target/config_components.h" "$src/source/COPYING.LGPLv2.1" "$prefix/metadata/"
 (cd "$prefix"&&find include lib metadata -type f ! -path metadata/installed.sha256 -print0|LC_ALL=C sort -z|xargs -0 sha256sum)> "$prefix/metadata/installed.sha256"
 validate_prefix
 echo "KODI_FFAUDIO_LIBRARY_BUILD_VALID"
fi
validate_prefix
cp "$prefix/metadata/"{config.h,config_components.h,COPYING.LGPLv2.1,installed.sha256} "$out/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DFFMPEG_PREFIX="$prefix" -DFIXTURE_DIR="$work/generated" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/files.txt";[[ "${#output_files[@]}" == 2 ]]
elf="${output_files[0]}";rpx="${output_files[1]}"
"${tool}readelf" -h -S "$elf">"$out/elf-readelf.txt"
"${tool}nm" -C "$elf">"$out/elf-nm.txt"
for sym in avformat_open_input av_read_frame avformat_close_input avcodec_find_decoder avcodec_send_packet avcodec_receive_frame avcodec_free_context av_frame_free av_packet_free avio_alloc_context avio_context_free av_channel_layout_compare;do
 grep -Eq "[[:space:]]T ${sym}$" "$out/elf-nm.txt"||{ echo "Missing native $sym";exit 1; }
done
python3 - "$elf" "$rpx" <<'PY'
import pathlib,struct,sys
for p,typ in zip(sys.argv[1:],(2,0xfe01)):
 d=pathlib.Path(p).read_bytes()
 if d[:6]!=b'\x7fELF\x01\x02' or struct.unpack_from('>HH',d,16)!=(typ,20):raise SystemExit("not ELF32 BE PPC expected type")
print("KODI_FFAUDIO_FORMAT_PASS")
PY
cp "$rpx" "$out/kodi-wiiu-ffaudio.rpx";cp "$work/gate/ffaudio.map" "$out/ffaudio.map"
(cd "$out"&&sha256sum kodi-wiiu-ffaudio.rpx>SHA256SUMS)
echo "KODI_FFAUDIO_BUILD_PASS (native execution not tested)"
size="$(du -sk "$prefix"|cut -f1)"
if ((size<=65536));then
 echo "KODI_FFAUDIO_PREFIX_BUILD_CACHE_ELIGIBLE size_kib=$size"
 if [[ -n "${GITHUB_OUTPUT:-}" ]];then printf 'cache_eligible=true\n' >> "$GITHUB_OUTPUT";fi
fi
