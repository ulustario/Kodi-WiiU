#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")"&&pwd -P)"
repo="$(cd "$root/.."&&pwd -P)"
[[ $# == 2 ]]||exit 2
mkdir -p "$1" "$2";work="$(cd "$1"&&pwd)";out="$(cd "$2"&&pwd)"
# Unchanged, validated audio builder owns cache identity and validation. Its
# intermediate RPX is not published by this gate.
base="$(mktemp -d "$work/base.XXXXXX")"
bash "$repo/kodi-ffaudio-gate/build.sh" "$base/work" "$repo/build/ffaudio-prefix" "$base/proof"
mapfile -t roots < <(find "$base/work" -maxdepth 1 -type d -name 'ffmpeg-source.*');[[ ${#roots[@]} == 1 ]];src="${roots[0]}"
fixture="$base/work/generated";prefix="$repo/build/ffaudio-prefix"
ax="$repo/kodi-ax-pcm-gate/source";ff="$repo/kodi-ffaudio-host"
python3 -B "$root/verify_guest.py" --selftest
sha256sum "$root/source/main.cpp" "$root/CMakeLists.txt" "$root/build.sh" "$root/verify_guest.py" "$ff/finite_audio.cpp" "$ff/finite_audio.hpp" "$ax/ax_pcm.cpp" "$ax/ax_pcm.hpp" "$ax/pcm_clock.hpp" "$fixture/fixture_audio.hpp" > "$out/source-proof.txt"
cp "$base/proof/"{source-commit.txt,ffmpeg-identity.txt,config.h,config_components.h,COPYING.LGPLv2.1,installed.sha256,target-archive-headers.txt,fixture-proof.txt} "$out/"
g++ -std=c++17 -DKODI_FFAX_HOST -Wall -Wextra -Werror -O2 -I"$ff" -I"$ax" -I"$fixture" -I"$src/source" -I"$src/host" "$root/source/main.cpp" "$ff/finite_audio.cpp" "$src/host/libavformat/libavformat.a" "$src/host/libavcodec/libavcodec.a" "$src/host/libavutil/libavutil.a" -lm -o "$work/host-test"
"$work/host-test"|tee "$out/host.log"
cat > "$work/host-expected.log" <<'EXPECTED'
KODI_FFAX_DECODE codec=aac rate=48000 frames=15360 errors=0 left=80df7c41 right=4d96c692
KODI_FFAX_DECODE codec=pcm_le rate=48000 frames=15360 errors=0 left=2d3ff29b right=782bf9aa
KODI_FFAX_DECODE codec=pcm_be rate=48000 frames=15360 errors=0 left=2d3ff29b right=782bf9aa
KODI_FFAX_HOST_PASS
EXPECTED
cmp "$work/host-expected.log" "$out/host.log"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DFFMPEG_PREFIX="$prefix" -DFIXTURE_DIR="$fixture" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t files < "$work/gate/files.txt";[[ ${#files[@]} == 2 ]]
tool="$DEVKITPPC/bin/powerpc-eabi-"
"${tool}readelf" -h -S "${files[0]}" > "$out/elf-readelf.txt"
"${tool}nm" -C "${files[0]}" > "$out/elf-nm.txt"
for sym in avformat_open_input av_read_frame avcodec_send_packet avcodec_receive_frame AXAcquireVoice AXGetVoiceOffsets AXInitWithParams AXSetVoiceSrcType AXRegisterAppFrameCallback AXQuit DCFlushRange;do grep -Eq "[[:space:]]T ${sym}$" "$out/elf-nm.txt";done
python3 - "${files[@]}" <<'PY'
import pathlib,struct,sys
for p,t in zip(sys.argv[1:],(2,0xfe01)):
 d=pathlib.Path(p).read_bytes()
 if d[:6]!=b'\x7fELF\x01\x02' or struct.unpack_from('>HH',d,16)!=(t,20):raise SystemExit('not ELF32 BE PPC expected type')
print('KODI_FFAX_FORMAT_PASS')
PY
cp "${files[1]}" "$out/kodi-wiiu-ffaudio-ax.rpx"
(cd "$out"&&sha256sum kodi-wiiu-ffaudio-ax.rpx>SHA256SUMS)
echo 'KODI_FFAX_BUILD_PASS (native execution not tested)'
