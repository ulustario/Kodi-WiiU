#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
prefix="$repo/build/kodi-platform-log-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
python3 -B "$root/stage_cpu.py" "$src" "$work/staged"
cp "$work/staged/"{clog-source-proof.txt,cpu-service-source-proof.txt} "$out/"
# Riuso identico del prefix già installato e verificato; nessun'altra cache.
bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/prior-work" "$work/prior-proof"
cp "$work/prior-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DLOG_PREFIX="$prefix" -DKODI_SOURCE="$src" -DKODI_STAGE="$work/staged" \
    -Dfmt_DIR="$prefix/lib/cmake/fmt" -Dspdlog_DIR="$prefix/lib/cmake/spdlog" \
    -DCMAKE_PREFIX_PATH="$prefix" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-cpu-service-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-cpu-service-gate.wuhb"
cp "$work/gate/kodi-cpu-service-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-cpu-service-gate.rpx kodi-wiiu-cpu-service-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()' \
    'CServiceBroker::GetCPUInfo()' 'CServiceBroker::RegisterCPUInfo(' 'CServiceBroker::UnregisterCPUInfo()' \
    'CCPUInfo::GetCPUInfo()' 'CCPUInfo::HasCoreId(' 'CCPUInfo::GetCoreInfo(' 'CCPUInfo::GetCoresUsageString[abi:cxx11]()' \
    'OSGetCoreCount' 'OSGetCoreId' 'OSGetSystemInfo'; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null || { echo "Simbolo assente: $symbol"; exit 1; }
done
echo "KODI_WIIU_CPU_SERVICE_BUILD_PASS (native execution not tested)"
