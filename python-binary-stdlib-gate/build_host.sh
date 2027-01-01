#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]];pin="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")"
# Original exact host build serves build tools. Generate frozen code before
# admitting static modules to the independent test archive; no host crypto
# tool becomes part of the test interpreter.
KODI_PY_ALLOC_TRACE=0 KODI_PY_RUN_STDLIB=0 bash "$repo/python-core-gate/build_host.sh" "$pin" "$work/core" "$out/core"
src="$work/core/Python-3.11.7";host="$work/core/host"
"$host/python" -I -S "$root/freeze_binary.py" "$src" "$root/source/binary_probe.py" "$work/frozen_binary.h" "$out/frozen-binary-proof.json"
printf '%s\n' 'e9f7d7edeb0fd33ee0f107b72c37b102544a87727cd324cbe0513ff53d66f1eb  '"$out/frozen-binary-proof.json" '661d20486ae71deddc44671a78ccee0ac342685a13b290eae4759eac80cdddc5  '"$work/frozen_binary.h" | sha256sum -c --strict | tee "$out/frozen-binary-identity.txt"
read -r -a libs <<< "$("$host/python" -I -S -c 'import sysconfig; print(sysconfig.get_config_var("LIBS"),sysconfig.get_config_var("SYSLIBS"))')"
base="$host/libpython3.11.a"
sha256sum "$base" > "$out/base-archive-sha256.txt"
# Original core archive lacking new static modules must fail isolated import.
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$host" -I"$src/Include" -I"$work" "$root/source/main.c" "$base" "${libs[@]}" -lpthread -o "$work/host-binary-negative"
if "$work/host-binary-negative" > "$out/host-binary-negative.log" 2>&1;then exit 1;fi
grep -F "No module named '_struct'" "$out/host-binary-negative.log"
grep -Fx 'KODI_PY_BINARY_EXIT rc=5' "$out/host-binary-negative.log"
python3 -B "$root/prepare_modules.py" "$src" "$host" "$out/module-proof.txt"
make -C "$host" -j"$(nproc)" libpython3.11.a > "$out/static-build.log" 2>&1
sha256sum "$base" > "$out/static-archive-sha256.txt"
[[ "$(cut -d' ' -f1 "$out/base-archive-sha256.txt")" != "$(cut -d' ' -f1 "$out/static-archive-sha256.txt")" ]]
grep -E '^[[:space:]]*\{"(_struct|_json)", PyInit_(_struct|_json)\},$' "$host/Modules/config.c" | tee "$out/registration-proof.txt"
[[ $(wc -l < "$out/registration-proof.txt") == 2 ]]
nm --defined-only "$base" > "$out/static-archive-symbols.txt"
for sym in PyInit__struct PyInit__json;do grep -Eq "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$sym$" "$out/static-archive-symbols.txt";done
if grep -Eq '[[:space:]]PyInit_(_ssl|_socket|_hashlib|_ctypes|_posixsubprocess|_multiprocessing|_posixshmem)$' "$out/static-archive-symbols.txt";then exit 1;fi
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$host" -I"$src/Include" -I"$work" "$root/source/main.c" "$base" "${libs[@]}" -lpthread -o "$work/host-binary-probe"
"$work/host-binary-probe" | tee "$out/host-binary.log"
python3 -B - "$out/host-binary.log" <<'PY'
import sys
from pathlib import Path
lines=Path(sys.argv[1]).read_text().splitlines();assert len(lines)==3
assert lines[0].startswith('KODI_PY_BINARY_INIT platform=linux version=3.11.7 ')
assert lines[1:]==['KODI_PY_BINARY_PASS struct_be=7 struct_le=7 struct_negative=3 json_bytes=74 json_negative=2 accel=1 pointer=8 big=0 finalize=0 kodi_api=0','KODI_PY_BINARY_EXIT rc=0']
print('KODI_PY_BINARY_STATIC_HOST_PASS')
PY
