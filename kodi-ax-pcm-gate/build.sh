#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 2 ]] || { echo "Uso: $0 <build-dir> <artifact-dir>" >&2; exit 2; }
mkdir -p "$1" "$2"
build="$(cd "$1" && pwd)"; out="$(cd "$2" && pwd)"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
  [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
  [[ "$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)" == "${GITHUB_SHA:?}" ]]
fi
g++ -std=c++17 -Wall -Wextra -Werror -O2 "$root/tests/pcm_clock.cpp" -o "$build/pcm-host"
"$build/pcm-host" | tee "$out/host.txt"
{
  git -c safe.directory="$repo" -C "$repo" rev-parse HEAD
  dkp-pacman -Q
  "$DEVKITPPC/bin/powerpc-eabi-g++" --version
  sha256sum "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPPC/bin/powerpc-eabi-g++" "$DEVKITPRO/tools/bin/elf2rpl"
  sha256sum "$root"/source/* "$root"/tests/* "$root"/CMakeLists.txt
} > "$out/source-toolchain.txt"
cmake -S "$root" -B "$build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$build" --parallel "$(nproc)"
mapfile -t output_files < "$build/files.txt"
[[ "${#output_files[@]}" == 2 ]]
elf="${output_files[0]}"; rpx="${output_files[1]}"
"$DEVKITPPC/bin/powerpc-eabi-readelf" -h -S "$elf" > "$out/elf-readelf.txt"
"$DEVKITPPC/bin/powerpc-eabi-nm" -C "$elf" > "$out/elf-nm.txt"
for sym in AXAcquireVoice AXSetVoiceOffsets AXGetVoiceOffsets AXSetVoiceDeviceMix AXSetVoiceSrcType AXSetVoiceState AXIsVoiceRunning AXFreeVoice AXQuit; do
  grep -Eq "[[:space:]]${sym}$" "$out/elf-nm.txt" || { echo "Missing native export $sym"; exit 1; }
done
python3 - "$elf" "$rpx" <<'PY'
import pathlib,struct,sys
for path,typ in zip(sys.argv[1:],(2,0xfe01)):
 d=pathlib.Path(path).read_bytes()
 if d[:6]!=b'\x7fELF\x01\x02' or struct.unpack_from('>HH',d,16)!=(typ,20):raise SystemExit("not ELF32 BE PPC expected type")
print("KODI_WIIU_AX_PCM_FORMAT_PASS")
PY
cp "$rpx" "$out/kodi-wiiu-ax-pcm.rpx";cp "$build/ax-pcm.map" "$out/ax-pcm.map"
(cd "$out" && sha256sum kodi-wiiu-ax-pcm.rpx > SHA256SUMS)
echo "KODI_WIIU_AX_PCM_BUILD_PASS (native execution not tested)"
