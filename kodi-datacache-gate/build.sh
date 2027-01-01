#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
logprefix="$repo/build/kodi-platform-log-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
python3 -B "$root/stage_datacache.py" "$src" "$work/staged" "$out/datacache-source-proof.txt"
cp "$work/staged/clog-source-proof.txt" "$out/"
python3 -B "$repo/kodi-critical-gate/stage_critical.py" "$src" "$work/staged" "$out/critical-source-proof.txt"
printf '%s\n' '#include "threads/CriticalSection.h"' | "$DEVKITPPC/bin/powerpc-eabi-g++" -mcpu=750 -meabi -mhard-float -D__WIIU__ -DTARGET_POSIX -I"$DEVKITPRO/wut/include" -I"$work/staged" -I"$repo/kodi-critical-gate/source" -E -x c++ - > "$work/preprocessor.txt"
grep -F 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CWiiURecursiveMutex>' "$work/preprocessor.txt" > "$out/target-preprocessor.txt"
if grep -Fq 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CRecursiveMutex>' "$work/preprocessor.txt"; then exit 1;fi
sha256sum "$DEVKITPRO/wut/include/coreinit/mutex.h" "$repo/kodi-critical-gate/source/wiiu_recursive_mutex.h" > "$out/wut-provider.sha256"
: > "$work/log-output.txt"
GITHUB_OUTPUT="$work/log-output.txt" bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/log-work" "$work/log-proof"
mkdir -p "$out/log"
cp "$work/log-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/log/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DLOG_PREFIX="$logprefix" -DKODI_SOURCE="$src" -DKODI_STAGE="$work/staged" \
    -Dfmt_DIR="$logprefix/lib/cmake/fmt" -Dspdlog_DIR="$logprefix/lib/cmake/spdlog" \
    -DCMAKE_PREFIX_PATH="$logprefix" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-datacache-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-datacache-gate.wuhb"
cp "$work/gate/kodi-datacache-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-datacache-gate.rpx kodi-wiiu-datacache-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CDataCacheCore::CDataCacheCore()' 'CDataCacheCore::~CDataCacheCore()' 'CDataCacheCore::Reset()' 'CDataCacheCore::GetPlayTimes(' 'CDataCacheCore::GetPlayPercentage()' 'CDataCacheCore::GetEditList() const' 'CDataCacheCore::SeekFinished(' 'CServiceBroker::CServiceBroker()' 'CServiceBroker::~CServiceBroker()' OSInitMutex OSLockMutex OSUnlockMutex OSCreateThread OSJoinThread; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null || { echo "Simbolo target mancante: $symbol" >&2; exit 1; }
done
if grep -E 'CDataCacheCore::GetInstance|CServiceBroker::GetDataCacheCore|CreateUUID|CSettingsComponent|GetAdvancedSettings' "$out/linked-symbols.txt"; then
    echo "Servizio globale non supportato e' stato collegato";exit 1
fi
mapfile -t objects < <(find "$work/gate" -type f \( -name 'DataCacheCore.cpp.obj' -o -name 'DataCacheCore.cpp.o' -o -name 'DataCacheCore.o' \))
[[ "${#objects[@]}" == 1 ]]
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${objects[0]}" > "$out/original-object-symbols.txt"
grep -F 'U CServiceBroker::GetDataCacheCore()' "$out/original-object-symbols.txt" >/dev/null
python3 -B - "$out/kodi-datacache-gate.map" <<'PY'
import re,sys
s=open(sys.argv[1]).read().split("Memory Configuration",1)[0]
assert re.search(r'\.text\._ZN14CDataCacheCore11GetInstanceEv\s+0x0+\s+0x[0-9a-f]+[^\n]*DataCacheCore(?:\.cpp)?\.(?:obj|o)',s), "GetInstance discarded section missing"
PY
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    if grep -Fxq 'cache_eligible=true' "$work/log-output.txt"; then
        printf 'log_cache_eligible=true\n' >> "$GITHUB_OUTPUT"
    fi
fi
echo "KODI_WIIU_DATACACHE_NATIVE_BUILD_PASS (native execution not tested)"
