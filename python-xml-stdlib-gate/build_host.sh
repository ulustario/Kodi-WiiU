#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]];pin="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")"
KODI_PY_ALLOC_TRACE=0 KODI_PY_RUN_STDLIB=0 bash "$repo/python-core-gate/build_host.sh" "$pin" "$work/core" "$out/core"
src="$work/core/Python-3.11.7";host="$work/core/host"
"$host/python" -I -S "$root/freeze_xml.py" "$src" "$root/source/xml_probe.py" "$work/frozen_xml.h" "$out/frozen-xml-proof.json"
printf '%s\n' '2ba9cd24ec9b2de619a8816aac8341fdeb9b7fd55416c3b48ec744c47e479a3f  '"$work/frozen_xml.h" '0168b74a5d6ba842cdfccddacf6c01cfaf1a5030e1a827d62293af3145763893  '"$out/frozen-xml-proof.json" | sha256sum -c --strict | tee "$out/frozen-xml-identity.txt"
read -r -a libs <<< "$("$host/python" -I -S -c 'import sysconfig; print(sysconfig.get_config_var("LIBS"),sysconfig.get_config_var("SYSLIBS"))')"
base="$host/libpython3.11.a";expat="$host/Modules/expat/libexpat.a"
sha256sum "$base" > "$out/base-archive-sha256.txt"
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$host" -I"$src/Include" -I"$work" "$root/source/main.c" "$base" "${libs[@]}" -lpthread -o "$work/host-xml-negative"
if "$work/host-xml-negative" > "$out/host-xml-negative.log" 2>&1;then exit 1;fi
grep -Fx "ModuleNotFoundError: No module named 'pyexpat'" "$out/host-xml-negative.log"
grep -Fx 'KODI_PY_XML_EXIT rc=5' "$out/host-xml-negative.log"
python3 -B "$root/prepare_modules.py" "$src" "$host" "$out/module-proof.txt"
make -C "$host" -j"$(nproc)" libpython3.11.a Modules/expat/libexpat.a > "$out/static-build.log" 2>&1
sha256sum "$base" "$expat" > "$out/static-archive-sha256.txt"
[[ "$(cut -d' ' -f1 "$out/base-archive-sha256.txt")" != "$(head -1 "$out/static-archive-sha256.txt"|cut -d' ' -f1)" ]]
grep -E '^[[:space:]]*\{"(pyexpat|_elementtree)", PyInit_(pyexpat|_elementtree)\},$' "$host/Modules/config.c" | tee "$out/registration-proof.txt"
[[ $(wc -l < "$out/registration-proof.txt") == 2 ]]
nm --defined-only "$base" > "$out/static-archive-symbols.txt";nm --defined-only "$expat" > "$out/expat-symbols.txt"
for sym in PyInit_pyexpat PyInit__elementtree;do grep -Eq "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$sym$" "$out/static-archive-symbols.txt";done
for sym in PyExpat_XML_ParserCreate PyExpat_XML_SetHashSalt;do grep -Eq "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$sym$" "$out/expat-symbols.txt";done
ar t "$expat" | tee "$out/expat-members.txt";printf '%s\n' xmlparse.o xmlrole.o xmltok.o | cmp - "$out/expat-members.txt"
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$host" -I"$src/Include" -I"$work" "$root/source/main.c" "$base" "$expat" "${libs[@]}" -lpthread -o "$work/host-xml-probe"
"$work/host-xml-probe" | tee "$out/host-xml.log"
python3 -B - "$out/host-xml.log" <<'PY'
from pathlib import Path
import sys
lines=Path(sys.argv[1]).read_text().splitlines()
assert len(lines)==3 and lines[0].startswith('KODI_PY_XML_INIT platform=linux version=3.11.7 ')
assert lines[1:]==['KODI_PY_XML_PASS starts=7 ends=7 malformed=4 utf8=12 accel=1 finalize=0 kodi_api=0','KODI_PY_XML_EXIT rc=0']
print('KODI_PY_XML_STATIC_HOST_PASS')
PY
