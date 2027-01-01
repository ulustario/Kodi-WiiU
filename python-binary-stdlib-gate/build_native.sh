#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]];pin="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
printf '%s\n' "$head" > "$out/source-commit.txt"
core="$work/core";proof="$work/core-proof";mkdir -p "$out/core-dependency"
if ! KODI_PY_ALLOC_TRACE=0 bash "$repo/python-core-gate/build_native.sh" "$pin" "$core" "$proof";then
  if [[ -d "$proof" ]];then find "$proof" -maxdepth 1 -type f \( -name '*.log' -o -name '*.txt' -o -name pyconfig.h \) -exec cp {} "$out/core-dependency/" \;;fi
  exit 1
fi
cp "$proof/"{source-commit.txt,cross-source-proof.txt,pyconfig.h,config.log,target-archive-headers.txt,target-ssize-abi.log,target-timezone-abi.log,tss-source-proof.txt,PYTHON3-VERSION,CPython-LICENSE,toolchain.txt} "$out/core-dependency/"
[[ "$(cat "$proof/source-commit.txt")" == "$head" ]]
src="$core/target-work/Python-3.11.7";host="$core/host-work/host";target="$core/target";lib="$target/libpython3.11.a";ppc="$DEVKITPPC/bin/powerpc-eabi"
# Isolated new target archive only: original target source/configure and all
# previous immutable RPXs are untouched. Setup.local first-rule semantics admit
# only two genuinely configured original modules into the new static archive.
sha256sum "$lib" > "$out/base-archive-sha256.txt"
python3 -B "$root/prepare_modules.py" "$src" "$target" "$out/module-proof.txt"
make -C "$target" -j"$(nproc)" libpython3.11.a > "$out/static-build.log" 2>&1
sha256sum "$lib" > "$out/static-archive-sha256.txt"
[[ "$(cut -d' ' -f1 "$out/base-archive-sha256.txt")" != "$(cut -d' ' -f1 "$out/static-archive-sha256.txt")" ]]
grep -E '^[[:space:]]*\{"(_struct|_json)", PyInit_(_struct|_json)\},$' "$target/Modules/config.c" | tee "$out/registration-proof.txt"
[[ $(wc -l < "$out/registration-proof.txt") == 2 ]]
"$ppc-readelf" -h "$lib" > "$out/static-archive-headers.txt"
python3 -B - "$out/static-archive-headers.txt" <<'PY'
import re,sys
s=open(sys.argv[1]).read();classes=re.findall(r'^\s*Class:\s*(.*?)$',s,re.M);endian=re.findall(r'^\s*Data:\s*(.*?)$',s,re.M);machines=re.findall(r'^\s*Machine:\s*(.*?)$',s,re.M)
assert len(classes)==len(endian)==len(machines)==147
assert all(x=='ELF32' for x in classes) and all('big endian' in x for x in endian) and all(x=='PowerPC' for x in machines)
print('KODI_PY_BINARY_ARCHIVE_PPC32_BE',len(classes))
PY
"$ppc-nm" --defined-only "$lib" > "$out/static-archive-symbols.txt"
for sym in PyInit__struct PyInit__json;do grep -Eq "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$sym$" "$out/static-archive-symbols.txt";done
"$host/python" -I -S "$root/freeze_binary.py" "$src" "$root/source/binary_probe.py" "$work/frozen_binary.h" "$out/frozen-binary-proof.json"
printf '%s\n' 'e9f7d7edeb0fd33ee0f107b72c37b102544a87727cd324cbe0513ff53d66f1eb  '"$out/frozen-binary-proof.json" '661d20486ae71deddc44671a78ccee0ac342685a13b290eae4759eac80cdddc5  '"$work/frozen_binary.h" | sha256sum -c --strict | tee "$out/frozen-binary-identity.txt"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DPYTHON_SOURCE="$src" -DPYTHON_BUILD="$target" -DPYTHON_LIBRARY="$lib" -DPYTHON_FROZEN_DIR="$work"
cmake --build "$work/gate" --parallel "$(nproc)" 2>&1 | tee "$out/native-link.log"
mapfile -t output_files < "$work/gate/gate-files.txt";[[ ${#output_files[@]} == 3 ]]
python3 -B "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-python-binary.rpx";cp "${output_files[2]}" "$out/kodi-wiiu-python-binary.wuhb";cp "$work/gate/python-binary.map" "$out/"
"$ppc-nm" --defined-only "${output_files[0]}" > "$out/linked-symbols.txt"
for sym in PyInit__struct PyInit__json __syscall_tls_create __syscall_tls_set __syscall_tls_get __syscall_tls_delete WiiUTssInit WiiUTssCleanupCurrent WiiUTssShutdown Py_PreInitialize Py_InitializeFromConfig PyImport_ImportModule PyObject_CallNoArgs Py_FinalizeEx;do
  grep -Eq "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$sym$" "$out/linked-symbols.txt" || { echo "Missing genuine static module/TSS symbol $sym";exit 1; }
done
grep -F '/python-tss-gate/source/wiiu_tss.o' "$work/gate/python-binary.map" > "$out/tss-linked-object.txt"
if grep -Eq '[[:space:]]PyInit_(_ssl|_socket|_hashlib|_ctypes|_posixsubprocess|_multiprocessing|_posixshmem)$' "$out/linked-symbols.txt";then exit 1;fi
(cd "$out" && sha256sum kodi-wiiu-python-binary.rpx kodi-wiiu-python-binary.wuhb > SHA256SUMS)
echo 'KODI_PY_BINARY_NATIVE_BUILD_PASS (RPX build-only, guest execution not verified)'
