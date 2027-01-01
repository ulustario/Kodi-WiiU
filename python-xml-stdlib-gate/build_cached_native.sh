#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)";repo="$(cd "$root/.." && pwd -P)"
[[ $# == 4 ]];pin="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")";package="$(realpath "$4")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)";[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
printf '%s\n' "$head" > "$out/source-commit.txt"
ppc="$DEVKITPPC/bin/powerpc-eabi";src="$work/core/target-work/Python-3.11.7";target="$work/core/target";host="$work/core/host-work/host";coreproof="$out/core-configure"
manifest=21ea3aa24ae23ac76fb9d5014f333b85b9ecea78202a67e227c920271e96d185
archive=af19ed1ce790e46c35acc35d21e31d0fcfeecd7b52861e7ba04d1676874d5cfc
lib="$work/libpython3.11-xml.a";expat="$target/Modules/expat/libexpat.a"
start=$SECONDS
bash "$root/configure_native.sh" "$pin" "$work/core" "$coreproof"
python3 -B "$repo/python-core-cache/package.py" verify --repo "$repo" --pin "$pin" --compiler "$ppc" --wut "$DEVKITPRO/wut" --source "$src" --target "$target" --package "$package" --manifest-sha "$manifest" | tee "$out/base-cache-proof.txt"
printf '%s\n' "$archive  $package/lib/libpython3.11.a" | sha256sum -c --strict | tee "$out/base-cache-sha256.txt"
echo "KODI_PY_CACHE_TIMING configure_and_host_seconds=$((SECONDS-start))" | tee "$out/timing.txt"
# The exact cached installed package is read only; fresh original make rules
# compile just the new static registration and two modules + bundled Expat.
python3 -B "$root/prepare_modules.py" "$src" "$target" "$out/module-proof.txt"
start=$SECONDS
make -C "$target" -j"$(nproc)" Modules/config.o Modules/pyexpat.o Modules/_elementtree.o Modules/expat/libexpat.a > "$out/static-build.log" 2>&1
[[ ! -e "$target/libpython3.11.a" ]]
python3 -B "$root/extend_archive.py" "$ppc-ar" "$package/lib/libpython3.11.a" "$target" "$lib" | tee "$out/private-archive-proof.txt"
printf '%s\n' "$archive  $package/lib/libpython3.11.a" | sha256sum -c --strict | tee -a "$out/base-cache-sha256.txt"
echo "KODI_PY_CACHE_TIMING extension_seconds=$((SECONDS-start)) base_archive_recompiled=0" | tee -a "$out/timing.txt"
"$ppc-ar" t "$expat" | tee "$out/expat-members.txt";printf '%s\n' xmlparse.o xmlrole.o xmltok.o | cmp - "$out/expat-members.txt"
"$ppc-readelf" -h "$lib" > "$out/static-archive-headers.txt";"$ppc-readelf" -h "$expat" > "$out/expat-archive-headers.txt"
python3 -B - "$out/static-archive-headers.txt" "$out/expat-archive-headers.txt" <<'PY'
import re,sys
from pathlib import Path
for p,n in zip(sys.argv[1:],(147,3)):
 s=Path(p).read_text();g=lambda k:re.findall(r'^\s*'+k+r':\s*(.*?)$',s,re.M)
 assert len(g('Class'))==len(g('Data'))==len(g('Machine'))==n and set(g('Class'))=={'ELF32'} and set(g('Machine'))=={'PowerPC'} and all('big endian' in x for x in g('Data'))
 print('KODI_PY_XML_NATIVE_ARCHIVE_PPC32_BE',n)
PY
"$ppc-nm" --defined-only "$lib" > "$out/static-archive-symbols.txt";"$ppc-nm" --defined-only "$expat" > "$out/expat-symbols.txt"
for sym in PyInit_pyexpat PyInit__elementtree;do grep -Eq "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$sym$" "$out/static-archive-symbols.txt";done
for sym in PyExpat_XML_ParserCreate PyExpat_XML_SetHashSalt;do grep -Eq "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$sym$" "$out/expat-symbols.txt";done
grep -E '^[[:space:]]*\{"(pyexpat|_elementtree)", PyInit_(pyexpat|_elementtree)\},$' "$target/Modules/config.c" | tee "$out/registration-proof.txt";[[ $(wc -l < "$out/registration-proof.txt") == 2 ]]
"$host/python" -I -S "$root/freeze_xml.py" "$src" "$root/source/xml_probe.py" "$work/frozen_xml.h" "$out/frozen-xml-proof.json"
printf '%s\n' '2ba9cd24ec9b2de619a8816aac8341fdeb9b7fd55416c3b48ec744c47e479a3f  '"$work/frozen_xml.h" '0168b74a5d6ba842cdfccddacf6c01cfaf1a5030e1a827d62293af3145763893  '"$out/frozen-xml-proof.json" | sha256sum -c --strict | tee "$out/frozen-xml-identity.txt"
# Same genuine host freezer build already exists. Reuse its archive in a
# private static host proof rather than launching a duplicate host build.
hostsrc="$work/core/host-work/Python-3.11.7";hostbase="$host/libpython3.11.a";hostlib="$work/libpython3.11-host-xml.a"
read -r -a hostlibs <<< "$("$host/python" -I -S -c 'import sysconfig; print(sysconfig.get_config_var("LIBS"),sysconfig.get_config_var("SYSLIBS"))')"
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$host" -I"$hostsrc/Include" -I"$work" "$root/source/main.c" "$hostbase" "${hostlibs[@]}" -lpthread -o "$work/host-xml-negative"
if "$work/host-xml-negative" > "$out/host-xml-negative.log" 2>&1;then exit 1;fi
grep -Fx "ModuleNotFoundError: No module named 'pyexpat'" "$out/host-xml-negative.log";grep -Fx 'KODI_PY_XML_EXIT rc=5' "$out/host-xml-negative.log"
python3 -B "$root/prepare_modules.py" "$hostsrc" "$host" "$out/host-module-proof.txt"
make -C "$host" -j"$(nproc)" Modules/config.o Modules/pyexpat.o Modules/_elementtree.o Modules/expat/libexpat.a > "$out/host-static-build.log" 2>&1
python3 -B "$root/extend_archive.py" ar "$hostbase" "$host" "$hostlib" | tee "$out/host-private-archive-proof.txt"
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$host" -I"$hostsrc/Include" -I"$work" "$root/source/main.c" "$hostlib" "$host/Modules/expat/libexpat.a" "${hostlibs[@]}" -lpthread -o "$work/host-xml-probe"
"$work/host-xml-probe" | tee "$out/host-xml.log"
python3 -B - "$out/host-xml.log" <<'PYHOST'
from pathlib import Path
import sys
lines=Path(sys.argv[1]).read_text().splitlines();assert len(lines)==3 and lines[0].startswith('KODI_PY_XML_INIT platform=linux version=3.11.7 ')
assert lines[1:]==['KODI_PY_XML_PASS starts=7 ends=7 malformed=4 utf8=12 accel=1 finalize=0 kodi_api=0','KODI_PY_XML_EXIT rc=0']
print('KODI_PY_XML_STATIC_HOST_PASS')
PYHOST
(
 cd "$repo"
 printf '%s\n' 'fb39833da12c520e7356553f342a756c2d5b77be86117a6dade5d412aa3eaeaf  python-tss-gate/source/wiiu_tss.c' '06a87f2a6997a3f3afd0540e03cf868e99b0e19a44a9d1bc53312191c575b5b0  python-tss-gate/source/wiiu_tss.h' | sha256sum -c --strict -
) | tee "$out/tss-source-proof.txt"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DPYTHON_SOURCE="$src" -DPYTHON_BUILD="$target" -DPYTHON_LIBRARY="$lib" -DEXPAT_LIBRARY="$expat" -DPYTHON_FROZEN_DIR="$work"
cmake --build "$work/gate" --parallel "$(nproc)" 2>&1 | tee "$out/native-link.log"
mapfile -t output_files < "$work/gate/gate-files.txt";[[ ${#output_files[@]} == 3 ]]
python3 -B "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-python-xml.rpx";cp "${output_files[2]}" "$out/kodi-wiiu-python-xml.wuhb";cp "$work/gate/python-xml.map" "$out/"
"$ppc-nm" --defined-only "${output_files[0]}" > "$out/linked-symbols.txt"
for sym in PyInit_pyexpat PyInit__elementtree __syscall_tls_create __syscall_tls_set __syscall_tls_get __syscall_tls_delete WiiUTssInit WiiUTssCleanupCurrent WiiUTssShutdown Py_PreInitialize Py_InitializeFromConfig PyImport_ImportModule PyObject_CallNoArgs Py_FinalizeEx;do grep -Eq "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$sym$" "$out/linked-symbols.txt";done
for sym in PyExpat_XML_ParserCreate PyExpat_XML_SetHashSalt;do grep -Eq "^[[:xdigit:]]+[[:space:]]+[Tt][[:space:]]+$sym$" "$out/linked-symbols.txt";done
if grep -Eq '[[:space:]]PyInit_(_ssl|_socket|_hashlib|_ctypes|_posixsubprocess|_multiprocessing|_posixshmem)$' "$out/linked-symbols.txt";then exit 1;fi
grep -F '/python-tss-gate/source/wiiu_tss.o' "$work/gate/python-xml.map" > "$out/tss-linked-object.txt"
(cd "$out" && sha256sum kodi-wiiu-python-xml.rpx kodi-wiiu-python-xml.wuhb > SHA256SUMS)
echo 'KODI_PY_XML_CACHED_NATIVE_BUILD_PASS (guest execution not yet verified)'
