#!/usr/bin/env bash
set -euo pipefail
mode="$1"; src="$(realpath "$2")"
mkdir -p "$3"; out="$(realpath "$3")"
here="$(cd "$(dirname "$0")" && pwd)"
test "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" = a3a448d26b8d560a65655dab2cd122994dc4e146
flags=(-std=c++17 -O2 -Wall -Wextra -Werror -isystem "$src/xbmc/addons/kodi-dev-kit/include")
if [[ "$mode" == native ]];then
  : "${DEVKITPPC:?}" "${DEVKITPRO:?}"
  prefix="$DEVKITPPC/bin/powerpc-eabi-"
  test "$("${prefix}g++" -dumpmachine)" = powerpc-eabi
  flags+=(-mcpu=750 -meabi -mhard-float -D__WIIU__ -D__WUT__ -DESPRESSO -isystem "$DEVKITPRO/wut/include")
  width=4; order='>'
elif [[ "$mode" == host ]];then
  prefix=""; width=8; order='<'
else exit 2
fi
"${prefix}g++" "${flags[@]}" -c "$here/contract.cpp" -o "$out/contract.o"
"${prefix}readelf" -h "$out/contract.o" > "$out/elf.txt"
"${prefix}nm" --defined-only "$out/contract.o" > "$out/symbols.txt"
"${prefix}nm" -u "$out/contract.o" > "$out/undefined.txt"
for sym in ADDON_Create ADDON_GetTypeVersion ADDON_GetTypeMinVersion; do
  grep -Eq "[[:space:]]T[[:space:]]$sym$" "$out/symbols.txt"
done
grep -Eq '[[:space:]]R[[:space:]]kodi_vfs_abi_layout$' "$out/symbols.txt"
if grep -E '[[:space:]](smb2_|socket|connect|send|recv)' "$out/undefined.txt"; then exit 1;fi
if [[ "$mode" == native ]];then
  grep -q ELF32 "$out/elf.txt";grep -q 'big endian' "$out/elf.txt";grep -q PowerPC "$out/elf.txt"
fi
"${prefix}objcopy" --dump-section ".vfs_layout=$out/layout.bin" "$out/contract.o"
python3 "$here/verify_layout.py" "$out/layout.bin" "$width" "$order"
(cd "$out" && sha256sum contract.o layout.bin > SHA256SUMS)
echo 'KODI_VFS_ADDON_ABI_BUILD_PASS compile-only no addon invocation'
