#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
pin="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")"
# Exact existing CPython bootstrap build and source archive verification.
KODI_PY_ALLOC_TRACE=0 KODI_PY_RUN_STDLIB=0 bash "$repo/python-core-gate/build_host.sh" "$pin" "$work/core" "$out/core"
src="$work/core/Python-3.11.7";host="$work/core/host"
"$host/python" -I -S "$root/freeze_stdlib.py" "$src" "$root/source/stdlib_probe.py" "$work/frozen_stdlib.h" "$out/frozen-stdlib-proof.json"
read -r -a libs <<< "$("$host/python" -I -S -c 'import sysconfig; print(sysconfig.get_config_var("LIBS"),sysconfig.get_config_var("SYSLIBS"))')"
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$host" -I"$src/Include" -I"$work" "$root/source/main.c" "$host/libpython3.11.a" "${libs[@]}" -lpthread -o "$work/host-stdlib-probe"
"$work/host-stdlib-probe" | tee "$out/host-frozen-stdlib.log"
python3 -B - "$out/host-frozen-stdlib.log" <<'PY'
import sys
from pathlib import Path
lines=Path(sys.argv[1]).read_text().splitlines()
assert len(lines)==3
assert lines[0].startswith('KODI_PY_STDLIB_INIT platform=linux version=3.11.7 ')
assert lines[1:] == ['KODI_PY_STDLIB_PASS json_bytes=74 strict=2 pure_json=1 thread=1 joined=1 ident_distinct=1 finalize=0 kodi_api=0','KODI_PY_STDLIB_EXIT rc=0']
print('KODI_PY_STDLIB_FROZEN_HOST_PROOF_PASS')
PY

# Missing actual frozen dependency must fail in the same isolated interpreter;
# leave the positive header and binary unchanged.
mkdir -p "$work/negative"
python3 -B - "$work/frozen_stdlib.h" "$work/negative/frozen_stdlib.h" <<'PYNEG'
import re,sys
from pathlib import Path
source=Path(sys.argv[1]).read_text()
match=re.search(r'^  \{"json\.encoder", frozen_(\d+), [^\n]+\},$',source,re.M)
assert match
index=match.group(1)
source,count=re.subn(r'^static const unsigned char frozen_'+index+r'\[\] = \{\n.*?^\};\n','',source,flags=re.M|re.S)
assert count==1
source=source.replace(match.group(0)+'\n','');Path(sys.argv[2]).write_text(source)
PYNEG
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$host" -I"$src/Include" -I"$work/negative" "$root/source/main.c" "$host/libpython3.11.a" "${libs[@]}" -lpthread -o "$work/host-stdlib-negative"
if "$work/host-stdlib-negative" > "$out/host-frozen-negative.log" 2>&1;then exit 1;fi
grep -F "No module named 'json.encoder'" "$out/host-frozen-negative.log"
grep -Fx 'KODI_PY_STDLIB_EXIT rc=5' "$out/host-frozen-negative.log"
