#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
ffprefix="$repo/build/ffmpeg-filter-prefix"
logprefix="$repo/build/kodi-platform-log-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
python3 -B "$root/stage_metadata.py" "$src" "$work/staged"
cp "$work/staged/"{clog-source-proof.txt,metadata-source-proof.txt} "$out/"
python3 -B "$repo/kodi-critical-gate/stage_critical.py" "$src" "$work/staged/locks" "$out/critical-source-proof.txt"
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object ffmpeg-gate/source/fixture_h264.h)" == c9a25143b1955c481b070100f4cc01d519f94a41 ]]
printf '%s\n' '#include "threads/CriticalSection.h"' | "$DEVKITPPC/bin/powerpc-eabi-g++" -mcpu=750 -meabi -mhard-float -D__WIIU__ -DTARGET_POSIX -I"$DEVKITPRO/wut/include" -I"$work/staged/locks" -I"$repo/kodi-critical-gate/source" -E -x c++ - > "$work/preprocessor.txt"
grep -F 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CWiiURecursiveMutex>' "$work/preprocessor.txt" > "$out/target-preprocessor.txt"
if grep -Fq 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CRecursiveMutex>' "$work/preprocessor.txt"; then exit 1;fi
sha256sum "$DEVKITPRO/wut/include/coreinit/mutex.h" "$repo/kodi-critical-gate/source/wiiu_recursive_mutex.h" > "$out/wut-provider.sha256"
# I due prefix esistenti sono identici e verificati integralmente. File
# output separati evitano che un cache hit/soglia autorizzi l'altro.
: > "$work/filter-output.txt"; : > "$work/log-output.txt"
GITHUB_OUTPUT="$work/filter-output.txt" bash "$repo/ffmpeg-filter-gate/build.sh" "$work/filter-work" "$ffprefix" "$work/filter-proof"
GITHUB_OUTPUT="$work/log-output.txt" bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/log-work" "$work/log-proof"
mkdir -p "$out/ffmpeg" "$out/log"
cp "$work/filter-proof/"{ffmpeg-identity.txt,installed.sha256,config.h,config_components.h,COPYING.LGPLv2.1,target-archive-headers.txt} "$out/ffmpeg/"
cp "$work/log-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/log/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DFFMPEG_PREFIX="$ffprefix" -DLOG_PREFIX="$logprefix" -DKODI_SOURCE="$src" -DKODI_STAGE="$work/staged" \
    -Dfmt_DIR="$logprefix/lib/cmake/fmt" -Dspdlog_DIR="$logprefix/lib/cmake/spdlog" \
    -DCMAKE_PREFIX_PATH="$logprefix" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-metadata-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-metadata-gate.wuhb"
cp "$work/gate/kodi-metadata-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-metadata-gate.rpx kodi-wiiu-metadata-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CDVDVideoCodecFFmpeg::UpdateName()' 'CDVDVideoCodecFFmpeg::GetHWAccel()' 'CProcessInfo::SetVideoDecoderName(' 'CDataCacheCore::SetVideoDecoderName(' 'CProcessInfo::SetVideoDimensions(' 'CDataCacheCore::SetVideoDimensions(' 'CProcessInfo::SetVideoPixelFormat(' 'CDataCacheCore::SetVideoPixelFormat(' \
    'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()' avcodec_open2 avcodec_send_packet avcodec_receive_frame av_get_pix_fmt_name OSInitMutex OSLockMutex OSUnlockMutex OSCreateThread OSJoinThread; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null || { echo "Simbolo target mancante: $symbol" >&2; exit 1; }
done
if grep -E 'CreateUUID|CSettingsComponent|GetAdvancedSettings' "$out/linked-symbols.txt"; then
    echo "Servizio globale non supportato e' stato collegato";exit 1
fi
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    if grep -Fxq 'cache_eligible=true' "$work/filter-output.txt"; then
        printf 'filter_cache_eligible=true\n' >> "$GITHUB_OUTPUT"
    fi
    if grep -Fxq 'cache_eligible=true' "$work/log-output.txt"; then
        printf 'log_cache_eligible=true\n' >> "$GITHUB_OUTPUT"
    fi
fi
echo "KODI_WIIU_METADATA_NATIVE_BUILD_PASS (native execution not tested)"
