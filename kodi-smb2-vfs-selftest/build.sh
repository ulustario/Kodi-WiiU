#!/usr/bin/env bash
set -euo pipefail
mode="$1"; kodi="$(realpath "$2")"; smb="$(realpath "$3")"
mkdir -p "$4" "$5"; work="$(realpath "$4")"; out="$(realpath "$5")"
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/.." && pwd)"
test "$(git -c safe.directory="$kodi" -C "$kodi" rev-parse HEAD)" = a3a448d26b8d560a65655dab2cd122994dc4e146
test "$(git -c safe.directory="$smb" -C "$smb" rev-parse HEAD)" = 62a861a043fadb69ee375464efb17e94099f8f76
python3 "$here/generate.py" "$work/seek_cases.hpp"
sha256sum "$work/seek_cases.hpp" > "$out/oracle.sha256"
if [[ "$mode" == host ]]; then
  g++ -std=c++17 -O2 -Wall -Wextra -Werror -I "$work" \
    -isystem "$kodi/xbmc/addons/kodi-dev-kit/include" -isystem "$smb/include" \
    "$here/main.cpp" "$repo/kodi-smb2-vfs-native-gate/contract.cpp" -o "$out/selftest-host"
  "$out/selftest-host"
elif [[ "$mode" == native ]]; then
  bash "$repo/kodi-smb2-vfs-native-gate/build.sh" native "$kodi" "$smb" "$out/contract"
  # Link the actual previously verified source contract object, not a second implementation.
  cmake -S "$here" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DKODI_SOURCE="$kodi" \
    -DSMB_SOURCE="$smb" -DCONTRACT_OBJECT="$out/contract/contract.o" -DGENERATED="$work"
  cmake --build "$work/gate" --parallel 2
  mapfile -t files < "$work/gate/gate-files.txt"
  test "${#files[@]}" = 2
  python3 - "${files[0]}" "${files[1]}" "$repo" <<'PY'
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(sys.argv[3])/'gate0'))
from verify_artifacts import header
header(pathlib.Path(sys.argv[1]),False)
header(pathlib.Path(sys.argv[2]),True)
PY
  tool="$DEVKITPPC/bin/powerpc-eabi-"
  "${tool}nm" "${files[0]}" > "$out/symbols.txt"
  for symbol in stat entry size seek read_size; do
    grep -Eq "[[:space:]]T[[:space:]]kodi_smb_offline_$symbol$" "$out/symbols.txt"
  done
  "${tool}nm" -u "${files[0]}" > "$out/undefined.txt"
  if grep -E '[[:space:]](smb2_|socket|connect|send|recv)' "$out/undefined.txt"; then exit 1; fi
  cp "${files[1]}" "$out/kodi-wiiu-vfs-selftest.rpx"
  (cd "$out" && sha256sum kodi-wiiu-vfs-selftest.rpx > SHA256SUMS)
  echo 'KODI_SMB_VFS_SELFTEST_BUILD_PASS native compile/link only'
else
  exit 2
fi
