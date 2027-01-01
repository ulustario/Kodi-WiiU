#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
[[ $# == 4 ]] || { echo "Uso: $0 LIBSMB2 ADDON WORK OUT";exit 2; }
src="$(realpath "$1")";addon="$(realpath "$2")";mkdir -p "$3" "$4";work="$(realpath "$3")";out="$(realpath "$4")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
tool="$DEVKITPPC/bin/powerpc-eabi-"
[[ "$("${tool}gcc" -dumpmachine)" == powerpc-eabi ]]
python3 -B "$root/source_audit.py" --lib "$src" --addon "$addon" | tee "$out/source-proof.txt"
# Equivalente al target wiiu_all originale, ma senza installare globalmente
# nel portlibs e senza programmi di esempio, servizi o prove di connessione.
cmake -S "$src" -B "$work" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DBUILD_SHARED_LIBS=OFF \
 -DENABLE_EXAMPLES=OFF -DENABLE_UTILS=OFF -DENABLE_LIBKRB5=OFF \
 -DENABLE_GSSAPI=OFF -DENABLE_LIBDCERPC=OFF -DENABLE_OPENSSL=OFF \
 -DCMAKE_INSTALL_PREFIX="$work/prefix" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
python3 - "$work/compile_commands.json" "$out/native-command-proof.txt" <<'PYFLAGS'
import json,sys
from pathlib import Path
commands=json.loads(Path(sys.argv[1]).read_text())
rows=[x["command"] for x in commands if x["file"].endswith("/lib/init.c")]
if len(rows)!=1:raise SystemExit("init.c command not unique")
command=rows[0]
if not all(x in command for x in ("powerpc-eabi-gcc","-DNEED_READV","-DNEED_WRITEV","-DNEED_GETLOGIN_R")):
 raise SystemExit("CafeOS flags not selected")
Path(sys.argv[2]).write_text(command+"\n")
PYFLAGS
cmake --build "$work" --parallel 2 --target smb2
archive="$work/lib/libsmb2.a"; [[ -s "$archive" ]]
"${tool}ar" t "$archive" > "$out/archive-members.txt"
"${tool}readelf" -h "$archive" > "$out/archive-headers.txt"
# Ogni oggetto deve essere il vero PowerPC32 BE, mai una libreria host.
awk '/Class:/{n++;if($0 !~ /ELF32/)bad=1}/Data:/{d++;if($0 !~ /big endian/)bad=1}/Machine:/{m++;if($0 !~ /PowerPC/)bad=1}END{exit !(n>0&&n==d&&n==m&&!bad)}' "$out/archive-headers.txt"
[[ "$(wc -l < "$out/archive-members.txt")" == "$(grep -c 'Class:' "$out/archive-headers.txt")" ]]
"${tool}nm" --defined-only "$archive" > "$out/archive-symbols.txt"
for symbol in smb2_open_async smb2_read_async smb2_pread_async smb2_lseek smb2_stat_async smb2_opendir_async smb2_readdir smb2_closedir smb2_close_async smb2_share_enum_async smb2_set_version smb2_utf8_to_utf16 smb2_win_to_timeval;do
 grep -Eq "[[:space:]][Tt][[:space:]]$symbol$" "$out/archive-symbols.txt"
done
"${tool}gcc" -std=gnu11 -Wall -Wextra -Werror -mcpu=750 -meabi -mhard-float -D__WIIU__ \
 -I"$src/include" -I"$DEVKITPRO/wut/include" -c "$root/api_contract.c" -o "$out/api-contract.o"
"${tool}readelf" -h "$out/api-contract.o" > "$out/api-contract-format.txt"
grep -q 'ELF32' "$out/api-contract-format.txt"
grep -q 'big endian' "$out/api-contract-format.txt"
grep -q 'PowerPC' "$out/api-contract-format.txt"
mkdir -p "$out/include";cp -r "$src/include/smb2" "$out/include/"
cp "$archive" "$out/libsmb2.a";cp "$src/COPYING" "$src/LICENCE-LGPL-2.1.txt" "$out/"
cp "$work/CMakeCache.txt" "$out/cmake-cache.txt"
printf '%s\n' "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" > "$out/libsmb2-source-commit.txt"
"${tool}gcc" --version > "$out/compiler.txt"
(cd "$out" && sha256sum libsmb2.a api-contract.o > SHA256SUMS)
echo "KODI_SMB2_NATIVE_ARCHIVE_BUILD_PASS (compile only; no RPX, no runtime, no SMB connections)"
