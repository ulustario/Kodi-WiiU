#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")"&&pwd -P)"
repo="$(cd "$root/.."&&pwd -P)"
[[ $# == 3 || $# == 4 ]]||exit 2
src="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")"
# Optional directory contains only exact already downloaded archives; still
# validates hashes. No lasting dependency cache or FFmpeg build/link needed.
archives="${4:-}"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/stage"
python3 -B "$root/stage_original.py" "$src" "$work/stage"
cp "$work/stage/"{clog-source-proof.txt,factory-source-proof.txt} "$out/"
[[ "$(git -C "$repo" hash-object kodi-xbt-unpack-gate/tests/host_sink.cpp)" == 77dfdfb724068240f004aae48ec714422fb82626 ]]
trap 'if [[ -f "$work/ff-config/ffbuild/config.log" ]];then cp "$work/ff-config/ffbuild/config.log" "$out/ffmpeg-config.log";fi' EXIT
fetch(){
 local name="$1" hash="$2" target="$3"
 if [[ -n "$archives" ]];then cp "$archives/$name" "$work/$name";else curl -fsSL --retry 2 --max-time 120 --proto '=https' --proto-redir '=https' "https://mirrors.kodi.tv/build-deps/sources/$name" -o "$work/$name";fi
 printf '%s  %s\n' "$hash" "$work/$name"|sha512sum -c
 mkdir -p "$target";tar -xzf "$work/$name" --strip-components=1 -C "$target"
 printf '%s  %s\n' "$hash" "$name" >> "$out/dependency-sha512.txt"
}
: > "$out/dependency-sha512.txt"
fetch fmt-9.1.0.tar.gz a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be "$work/fmt"
fetch spdlog-1.10.0.tar.gz e82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666 "$work/spdlog"
fetch ffmpeg-6.0.1.tar.gz 945e34840092dc0fd3824eb1af2be79868af2afb4fe13159b19a9bcfc464cc4d53243c13ff065199290e9393ddbf4b1c5c8abccf83a31a31d6c7490e499fd1fc "$work/ffmpeg"
mkdir -p "$work/ff-config"
(cd "$work/ff-config"&& "$work/ffmpeg/configure" --disable-everything --disable-programs --disable-doc --disable-network --disable-autodetect --disable-asm --disable-shared --enable-static) > "$out/ffmpeg-configure.log" 2>&1
[[ -s "$work/ff-config/libavutil/avconfig.h" ]]
cp "$work/ff-config/libavutil/avconfig.h" "$out/"
u="$src/xbmc"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -Wno-unused-parameter -pthread -ffunction-sections -fdata-sections -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS -DTARGET_POSIX \
 -I"$work/stage" -I"$u" -I"$u/platform/posix" \
 -isystem "$work/fmt/include" -isystem "$work/spdlog/include" -isystem "$work/ff-config" -isystem "$work/ffmpeg" \
 "$root/source/main.cpp" "$work/stage/original_bodies.cpp" "$work/stage/kodi_clog_original.cpp" "$u/cores/AudioEngine/AESinkFactory.cpp" "$u/cores/AudioEngine/Utils/AEChannelInfo.cpp" "$u/cores/AudioEngine/Utils/AEDeviceInfo.cpp" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" \
 -Wl,--gc-sections,-Map,"$out/host.map" -o "$work/host-test"
nm -C "$work/host-test" > "$out/host-symbols.txt"
for sym in 'AE::CAESinkFactory::RegisterSink(' 'AE::CAESinkFactory::EnumerateEx(' 'AE::CAESinkFactory::ParseDevice(' 'AE::CAESinkFactory::Create(' 'AE::CAESinkFactory::ClearSinks()' 'AE::CAESinkFactory::Cleanup()' 'CServiceBroker::GetActiveAE()' 'AEDelayStatus::SetDelay(' 'AEDelayStatus::GetDelay() const' 'CAEDeviceInfo::ToDeviceString(';do grep ' T ' "$out/host-symbols.txt"|grep -F "$sym";done
"$work/host-test"|tee "$out/host.log"
grep -Fxq 'KODI_AE_FACTORY_HOST_PASS (finite PCM memory sink, no AX or ActiveAE proof)' "$out/host.log"
