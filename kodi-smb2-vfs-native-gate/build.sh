#!/usr/bin/env bash
set -euo pipefail
mode="$1"; kodi="$(realpath "$2")"; smb="$(realpath "$3")"
mkdir -p "$4"; out="$(realpath "$4")"
here="$(cd "$(dirname "$0")" && pwd)"
test "$(git -c safe.directory="$kodi" -C "$kodi" rev-parse HEAD)" = a3a448d26b8d560a65655dab2cd122994dc4e146
test "$(git -c safe.directory="$smb" -C "$smb" rev-parse HEAD)" = 62a861a043fadb69ee375464efb17e94099f8f76
flags=(-std=c++17 -O2 -Wall -Wextra -Werror -isystem "$kodi/xbmc/addons/kodi-dev-kit/include" -isystem "$smb/include")
if [[ "$mode" == host ]]; then
  bash "$here/../kodi-smb2-vfs-offline/host.sh" "$kodi" "$smb" "$out/prior"
  g++ "${flags[@]}" "$here/contract.cpp" "$here/test.cpp" -o "$out/entry-host"
  "$out/entry-host"
elif [[ "$mode" == native ]]; then
  : "${DEVKITPPC:?}" "${DEVKITPRO:?}"
  tool="$DEVKITPPC/bin/powerpc-eabi-"
  test "$("${tool}g++" -dumpmachine)" = powerpc-eabi
  flags+=(-mcpu=750 -meabi -mhard-float -D__WIIU__ -D__WUT__ -DESPRESSO -isystem "$DEVKITPRO/wut/include")
  printf '%q ' "${tool}g++" "${flags[@]}" -c "$here/contract.cpp" -o "$out/contract.o" > "$out/command.txt"
  "${tool}g++" "${flags[@]}" -c "$here/contract.cpp" -o "$out/contract.o"
  "${tool}readelf" -h "$out/contract.o" > "$out/elf.txt"
  "${tool}nm" --defined-only "$out/contract.o" > "$out/symbols.txt"
  "${tool}nm" -u "$out/contract.o" > "$out/undefined.txt"
  grep -q ELF32 "$out/elf.txt"
  grep -q 'big endian' "$out/elf.txt"
  grep -q PowerPC "$out/elf.txt"
  for symbol in stat entry size seek read_size; do
    grep -Eq "[[:space:]]T[[:space:]]kodi_smb_offline_$symbol$" "$out/symbols.txt"
  done
  if grep -E '[[:space:]](smb2_|socket|connect|send|recv)' "$out/undefined.txt"; then exit 1; fi
  (cd "$out" && sha256sum contract.o > SHA256SUMS)
  echo 'KODI_SMB_VFS_NATIVE_CONTRACT_PASS compile-only network=0'
else
  exit 2
fi
