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
python3 -B "$root/stage_metadata.py" "$src" "$work/staged"
cp "$work/staged/"{clog-source-proof.txt,metadata-source-proof.txt} "$out/"
python3 -B "$repo/kodi-critical-gate/stage_critical.py" "$src" "$work/staged/locks" "$out/critical-source-proof.txt"
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object ffmpeg-gate/source/fixture_h264.h)" == c9a25143b1955c481b070100f4cc01d519f94a41 ]]
tmp="$(mktemp -d "$work/host-log-sources.XXXXXX")"
mkdir "$tmp/fmt" "$tmp/spdlog" "$tmp/ffmpeg" "$tmp/ffbuild"
fmt_sha=a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be
spdlog_sha=e82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/fmt-9.1.0.tar.gz -o "$tmp/fmt.tar.gz"
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/spdlog-1.10.0.tar.gz -o "$tmp/spdlog.tar.gz"
printf '%s  %s\n' "$fmt_sha" "$tmp/fmt.tar.gz" "$spdlog_sha" "$tmp/spdlog.tar.gz" | sha512sum -c
tar -xzf "$tmp/fmt.tar.gz" --strip-components=1 -C "$tmp/fmt"
tar -xzf "$tmp/spdlog.tar.gz" --strip-components=1 -C "$tmp/spdlog"
cp "$tmp/fmt/LICENSE.rst" "$out/host-fmt-LICENSE.rst"
cp "$tmp/spdlog/LICENSE" "$out/host-spdlog-LICENSE"
# FFmpeg 6.0.1 stesso archivio upstream del prefisso target, build host distinta.
[[ "$(git -c safe.directory="$src" -C "$src" hash-object tools/depends/target/ffmpeg/FFMPEG-VERSION)" == f2ba09402e25a7b749eb44dbc132aea1cf59125b ]]
trap 'if [[ -f "$tmp/ffbuild/ffbuild/config.log" ]]; then cp "$tmp/ffbuild/ffbuild/config.log" "$out/ffmpeg-config.log"; fi' EXIT
ffsha=945e34840092dc0fd3824eb1af2be79868af2afb4fe13159b19a9bcfc464cc4d53243c13ff065199290e9393ddbf4b1c5c8abccf83a31a31d6c7490e499fd1fc
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/ffmpeg-6.0.1.tar.gz -o "$tmp/ffmpeg.tar.gz"
printf '%s  %s\n' "$ffsha" "$tmp/ffmpeg.tar.gz" | sha512sum -c
tar -xzf "$tmp/ffmpeg.tar.gz" --strip-components=1 -C "$tmp/ffmpeg"
ffprefix="$work/ffmpeg-install"
(
 cd "$tmp/ffbuild"
 "$tmp/ffmpeg/configure" --prefix="$ffprefix" --enable-static --disable-shared --disable-gpl --disable-nonfree --disable-version3 \
  --disable-autodetect --disable-network --disable-programs --disable-doc --disable-debug --disable-runtime-cpudetect \
  --disable-asm --disable-x86asm --disable-pthreads --disable-w32threads --disable-os2threads \
  --disable-bzlib --disable-lzma --disable-iconv --disable-zlib \
  --disable-everything --enable-decoder=h264 --enable-parser=h264 --disable-avformat --disable-protocols \
  --enable-avfilter --enable-swscale --enable-filter=null --disable-swresample --disable-postproc --disable-avdevice
 make -j"$(nproc)"
 make install
)
cp "$tmp/ffbuild/"{config.h,config_components.h} "$out/"
cp "$tmp/ffmpeg/COPYING.LGPLv2.1" "$out/"
cp "$src/tools/depends/target/ffmpeg/FFMPEG-VERSION" "$out/"
grep -Fx "SHA512=$ffsha" "$src/tools/depends/target/ffmpeg/FFMPEG-VERSION" >/dev/null
for flag in 'CONFIG_H264_DECODER 1' 'CONFIG_NULL_FILTER 1' 'CONFIG_NETWORK 0';do
 grep -Fx "#define $flag" "$tmp/ffbuild/config_components.h" "$tmp/ffbuild/config.h" >/dev/null
done
sha256sum "$ffprefix/lib/"lib{avfilter,swscale,avcodec,avutil}.a > "$out/ffmpeg-host-sha256.txt"
# Riuso sink host autentico già verificato per XBT.
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-xbt-unpack-gate/tests/host_sink.cpp)" == 77dfdfb724068240f004aae48ec714422fb82626 ]]
g++ -std=c++17 -O2 -Wall -Wextra -Werror -Wno-unused-parameter -pthread -ffunction-sections -fdata-sections \
 -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS -DTARGET_POSIX \
 -I"$work/staged" -I"$work/staged/locks" -I"$repo/ffmpeg-gate/source" -I"$src/xbmc" -I"$src/xbmc/settings/lib" -I"$src/xbmc/utils" -I"$src/xbmc/platform/posix/threads" \
 -isystem "$tmp/fmt/include" -isystem "$tmp/spdlog/include" -isystem "$ffprefix/include" \
 "$work/staged/"*.cpp "$work/staged/locks/platform/posix/threads/RecursiveMutex.cpp" "$root/source/main.cpp" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" \
 "$ffprefix/lib/libavfilter.a" "$ffprefix/lib/libswscale.a" "$ffprefix/lib/libavcodec.a" "$ffprefix/lib/libavutil.a" -lm -Wl,--gc-sections,-Map,"$out/metadata-host.map" -o "$work/metadata-host"
nm -C "$work/metadata-host" > "$out/metadata-host-symbols.txt"
if grep -E 'CreateUUID|CSettingsComponent|GetAdvancedSettings' "$out/metadata-host-symbols.txt"; then
    echo "Servizio globale non supportato e' stato collegato";exit 1
fi
"$work/metadata-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
