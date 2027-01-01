#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
pin="$(realpath "$1")"; mkdir -p "$2" "$3"
work="$(realpath "$2")"; out="$(realpath "$3")"
: "${DEVKITPRO:?DEVKITPRO mancante}" "${DEVKITPPC:?DEVKITPPC mancante}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
printf '%s\n' "$head" > "$out/source-commit.txt"
# Build a compatible exact host Python in this same container for freeze tools.
mkdir -p "$out/host"
KODI_PY_RUN_STDLIB=0 bash "$root/build_host.sh" "$pin" "$work/host-work" "$out/host"
host="$work/host-work/host/python"
# Separate source tree: target-only narrow source admission and exclusions.
mkdir -p "$work/target-work"
cp "$work/host-work/Python-3.11.7.tar.xz" "$work/target-work/"
bash "$root/fetch_source.sh" "$pin" "$work/target-work"
src="$work/target-work/Python-3.11.7"
python3 -B "$root/prepare_cross.py" "$src" "$out/cross-source-proof.txt"
mkdir -p "$work/target/Modules"
cp "$src/Modules/Setup.local" "$work/target/Modules/Setup.local"
ppc="$DEVKITPPC/bin/powerpc-eabi"
flags="-mcpu=750 -meabi -mhard-float -D__WIIU__"
(
  cd "$work/target"
  # Configure must probe genuine WUT headers and linker; no POSIX feature
  # macros are forged. EABI has no /dev/ptmx or /dev/ptc device paths.
  env CC="$ppc-gcc" CXX="$ppc-g++" AR="$ppc-ar" RANLIB="$ppc-ranlib" READELF="$ppc-readelf" \
    CPPFLAGS="$flags -I$DEVKITPRO/wut/include" \
    CFLAGS="-O2 -g0 -ffunction-sections -fdata-sections $flags" \
    LDFLAGS="-specs=$DEVKITPRO/wut/share/wut.specs -L$DEVKITPRO/wut/lib" LIBS="-lwut -lm" \
    DYNLOADFILE=dynload_stub.o ac_cv_file__dev_ptmx=no ac_cv_file__dev_ptc=no \
    "$src/configure" --host=powerpc-eabi --build="$("$src/config.guess")" --prefix="$work/target-prefix" \
    --with-build-python="$host" --disable-shared --without-ensurepip --disable-test-modules \
    --without-pymalloc --disable-ipv6 --without-system-expat
) > "$out/target-configure.log" 2>&1 || { cp "$work/target/config.log" "$out/" || true; exit 1; }
cp "$work/target/config.log" "$work/target/pyconfig.h" "$out/"
printf '#include "pyconfig.h"\n' | "$ppc-gcc" -E -dM -I"$work/target" -x c - > "$out/target-config-macros.txt"
grep -Eq '^#define WORDS_BIGENDIAN 1$' "$out/target-config-macros.txt"
grep -Eq '^#define SIZEOF_VOID_P 4' "$work/target/pyconfig.h"
grep -Eq '^MACHDEP[[:space:]]*=[[:space:]]*wiiu$' "$work/target/Makefile"
grep -Eq '^DYNLOADFILE[[:space:]]*=[[:space:]]*dynload_stub.o$' "$work/target/Makefile"
# Prove the actual signed target ABI before compiling CPython. Never
# supply a fabricated capability or substitute an unchecked integer macro.
cat > "$work/ssize-abi.c" <<'C'
#include <Python.h>
#include <stdint.h>
_Static_assert(sizeof(ssize_t) == 4, "native ssize_t width");
_Static_assert((ssize_t)-1 < 0, "native ssize_t signedness");
_Static_assert(sizeof(Py_ssize_t) == sizeof(ssize_t), "Python ssize ABI");
_Static_assert(sizeof(size_t) == sizeof(intptr_t), "equal size and pointer widths");
_Static_assert(PY_SSIZE_T_MAX == INT32_MAX, "signed upper limit");
_Static_assert(PY_SSIZE_T_MIN == INT32_MIN, "signed lower limit");
C
"$ppc-gcc" -std=c11 $flags -I"$DEVKITPRO/wut/include" -I"$work/target" -I"$src/Include" \
  -c "$work/ssize-abi.c" -o "$work/ssize-abi.o" > "$out/target-ssize-abi.log" 2>&1
printf 'KODI_PY_CORE_SSIZE_ABI_PASS signed=1 bytes=4 max=2147483647 min=-2147483648\n' | tee -a "$out/target-ssize-abi.log"
# Verify real newlib timezone declarations AND linker symbols under the same
# feature configuration as CPython; this binary is a build-only ABI check.
cat > "$work/timezone-abi.c" <<'C'
#include "pyconfig.h"
#include <time.h>
static long *volatile offset = &_timezone;
static int *volatile daylight_flag = &_daylight;
static char **volatile names = tzname;
int main(void)
{
    tzset();
    return (*offset != 0) || (*daylight_flag != 0) || (names[0] != 0);
}
C
"$ppc-gcc" -std=c11 -Werror=implicit-function-declaration -O2 $flags -I"$DEVKITPRO/wut/include" -I"$work/target" \
  -specs="$DEVKITPRO/wut/share/wut.specs" -L"$DEVKITPRO/wut/lib" "$work/timezone-abi.c" -lwut -lm \
  -o "$work/timezone-abi.elf" > "$out/target-timezone-abi.log" 2>&1
printf 'KODI_PY_CORE_TIMEZONE_ABI_LINK_PASS platform=newlib timezone=_timezone daylight=_daylight tzname=posix\n' | tee -a "$out/target-timezone-abi.log"
make -C "$work/target" -j"$(nproc)" libpython3.11.a > "$out/target-build.log" 2>&1
lib="$work/target/libpython3.11.a"
"$ppc-readelf" -h "$lib" > "$out/target-archive-headers.txt"
python3 -B - "$out/target-archive-headers.txt" <<'PY'
import re,sys
s=open(sys.argv[1]).read()
classes=re.findall(r'^\s*Class:\s*(.*?)$',s,re.M)
data=re.findall(r'^\s*Data:\s*(.*?)$',s,re.M)
machines=re.findall(r'^\s*Machine:\s*(.*?)$',s,re.M)
assert len(classes)==len(data)==len(machines)>100
assert all(x=='ELF32' for x in classes)
assert all('big endian' in x for x in data)
assert all(x=='PowerPC' for x in machines)
print('KODI_PY_CORE_ARCHIVE_PPC32_BE',len(classes))
PY
"$ppc-nm" --defined-only "$lib" > "$out/target-archive-symbols.txt"
# The frozen test code is generated by the exact host build, byte-identical to host proof.
cp "$work/host-work/frozen_probe.h" "$work/frozen_probe.h"
cp "$out/host/frozen-proof.json" "$out/frozen-proof.json"
# Exact provider independently qualified on both verified Cemu backends.
# Reject any unqualified changes to the two provider source files.
(
  cd "$repo"
  printf '%s\n' \
    'fb39833da12c520e7356553f342a756c2d5b77be86117a6dade5d412aa3eaeaf  python-tss-gate/source/wiiu_tss.c' \
    '06a87f2a6997a3f3afd0540e03cf868e99b0e19a44a9d1bc53312191c575b5b0  python-tss-gate/source/wiiu_tss.h' | sha256sum -c --strict -
) | tee "$out/tss-source-proof.txt"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DPYTHON_SOURCE="$src" \
  -DPYTHON_BUILD="$work/target" -DPYTHON_LIBRARY="$lib" -DPYTHON_FROZEN_DIR="$work" \
  -DKODI_PY_ALLOC_TRACE="${KODI_PY_ALLOC_TRACE:-0}"
cmake --build "$work/gate" --parallel "$(nproc)" 2>&1 | tee "$out/native-link.log"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ ${#output_files[@]} == 3 ]]
python3 -B "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-python-core.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-python-core.wuhb"
cp "$work/gate/python-core.map" "$out/"
"$ppc-nm" --defined-only "${output_files[0]}" > "$out/linked-symbols.txt"
# Strong definitions must be present in the final linked executable, not
# merely weak declarations or a provider object in an unused archive.
for symbol in __syscall_tls_create __syscall_tls_set __syscall_tls_get __syscall_tls_delete WiiUTssInit WiiUTssCleanupCurrent WiiUTssShutdown; do
  grep -Eq "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$symbol$" "$out/linked-symbols.txt" || { echo "Missing strong TSS symbol $symbol";exit 1; }
done
grep -F '/python-tss-gate/source/wiiu_tss.o' "$work/gate/python-core.map" > "$out/tss-linked-object.txt"
echo 'KODI_PY_CORE_TSS_STRONG_LINK_PASS provider=standalone-qualified hooks=4' | tee "$out/tss-link-proof.txt"
for symbol in Py_PreInitialize Py_InitializeFromConfig PyImport_AppendInittab PyImport_ImportModule PyObject_CallNoArgs Py_FinalizeEx; do
  grep -Eq "[[:space:]]$symbol$" "$out/linked-symbols.txt" || { echo "Missing CPython symbol $symbol";exit 1; }
done
if grep -Eq '[[:space:]]PyInit_(_ssl|_socket|_hashlib|_ctypes|_posixsubprocess|_multiprocessing|_posixshmem)$' "$out/linked-symbols.txt"; then
  echo 'Unexpected prohibited module linked into offline probe';exit 1
fi
(cd "$out" && sha256sum kodi-wiiu-python-core.rpx kodi-wiiu-python-core.wuhb > SHA256SUMS)
cp "$pin" "$out/PYTHON3-VERSION"; cp "$src/LICENSE" "$out/CPython-LICENSE"
"$ppc-gcc" --version | head -1 > "$out/toolchain.txt"
echo 'KODI_PY_CORE_NATIVE_BUILD_PASS (RPX build-only; guest execution not yet verified)'
