#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
[[ $# == 3 ]]
pin="$(realpath "$1")"; mkdir -p "$2" "$3"
work="$(realpath "$2")"; out="$(realpath "$3")"
# Exact CPython host build, independent of system Python ABI.
bash "$root/fetch_source.sh" "$pin" "$work"
src="$work/Python-3.11.7"
mkdir -p "$work/host"
(
  cd "$work/host"
  env -u CFLAGS -u CPPFLAGS -u LDFLAGS -u LIBS CC=cc CXX=c++ AR=ar RANLIB=ranlib "$src/configure" --disable-shared --without-ensurepip --disable-test-modules --without-pymalloc --prefix="$work/host-prefix"
  make -j"$(nproc)"
) > "$out/host-build.log" 2>&1
host="$work/host/python"
"$host" -I -S -c 'import sys; assert sys.version_info[:3] == (3, 11, 7); print(sys.version)' | tee "$out/host-version.txt"
"$host" -I -S "$root/freeze_probe.py" "$src" "$root/source/offline_probe.py" "$work/frozen_probe.h" "$out/frozen-proof.json"
# Link the actual static libpython built above, not the system Python.
read -r -a libs <<< "$("$host" -I -S -c 'import sysconfig; print(sysconfig.get_config_var("LIBS"),sysconfig.get_config_var("SYSLIBS"))')"
trace_flags=()
if [[ "${KODI_PY_ALLOC_TRACE:-0}" == 1 ]]; then trace_flags=(-DKODI_PY_CORE_ALLOC_TRACE); fi
cc -std=c11 -O2 -Wall -Wextra -Werror "${trace_flags[@]}" -I"$work/host" -I"$src/Include" -I"$work" "$root/source/main.c" "$work/host/libpython3.11.a" "${libs[@]}" -lpthread -o "$work/host-probe"
"$work/host-probe" 2>&1 | tee "$out/host-proof.log"
python3 -B "$root/verify_log.py" --platform linux --log "$out/host-proof.log"
python3 -B "$root/verify_log.py" --selftest
if [[ "${KODI_PY_ALLOC_TRACE:-0}" == 1 ]]; then
  # Separate child: enforce a real host memory limit and observe original
  # allocator NULL behavior. Never change the probe's heap or target runtime.
  cc -std=c11 -O2 -Wall -Wextra -Werror -I"$work/host" -I"$src/Include" -I"$root/source" \
    "$root/source/test_alloc_trace_host.c" "$work/host/libpython3.11.a" "${libs[@]}" -lpthread -o "$work/host-alloc-failure"
  "$work/host-alloc-failure" | tee "$out/host-alloc-failure.log"
fi
if [[ "${KODI_PY_RUN_STDLIB:-1}" == 1 ]]; then
  "$host" -I -S "$root/host_stdlib_probe.py" "$root/sample-addon" "$work/stdlib-work" | tee "$out/host-stdlib.log"
else
  printf 'KODI_PY_STDLIB_HOST_SKIPPED native bootstrap prerequisites only\n' > "$out/host-stdlib.log"
fi
cp "$pin" "$out/PYTHON3-VERSION"; cp "$src/LICENSE" "$out/CPython-LICENSE"
