#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
ffprefix="$repo/build/ffmpeg-postproc-prefix"
logprefix="$repo/build/kodi-platform-log-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
python3 -B "$repo/kodi-buffer-gate/stage_original.py" "$src" "$work/staged"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
python3 -B "$repo/kodi-buffer-manager-gate/stage_manager.py" "$src" "$work/staged"
python3 -B "$repo/kodi-cpu-service-gate/stage_cpu.py" "$src" "$work/staged"
python3 -B "$root/stage_postproc.py" "$src" "$work/staged"
cp "$work/staged/"{source-proof.txt,clog-source-proof.txt,buffer-manager-source-proof.txt,cpu-service-source-proof.txt,original-postproc-source-proof.txt} "$out/"
# I due prefix esistenti sono identici e verificati integralmente. File
# output separati evitano che un cache hit/soglia autorizzi l'altro.
: > "$work/postproc-output.txt"; : > "$work/log-output.txt"
GITHUB_OUTPUT="$work/postproc-output.txt" bash "$repo/ffmpeg-postproc-gate/build.sh" "$work/postproc-work" "$ffprefix" "$work/postproc-proof"
GITHUB_OUTPUT="$work/log-output.txt" bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/log-work" "$work/log-proof"
mkdir -p "$out/ffmpeg" "$out/log"
cp "$work/postproc-proof/"{ffmpeg-identity.txt,installed.sha256,config.h,config_components.h,COPYING.GPLv2,COPYING.LGPLv2.1,target-archive-headers.txt} "$out/ffmpeg/"
cp "$work/log-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/log/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DFFMPEG_PREFIX="$ffprefix" -DLOG_PREFIX="$logprefix" -DKODI_SOURCE="$src" -DKODI_STAGE="$work/staged" \
    -Dfmt_DIR="$logprefix/lib/cmake/fmt" -Dspdlog_DIR="$logprefix/lib/cmake/spdlog" \
    -DCMAKE_PREFIX_PATH="$logprefix" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-postproc-wrapper-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-postproc-wrapper-gate.wuhb"
cp "$work/gate/kodi-postproc-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-postproc-wrapper-gate.rpx kodi-wiiu-postproc-wrapper-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CDVDVideoPPFFmpeg::Process(' 'CDVDVideoPPFFmpeg::SetType(' 'CDVDVideoPPFFmpeg::CheckInit(' \
    'CDVDVideoPPFFmpeg::~CDVDVideoPPFFmpeg()' 'VideoPicture::Reset()' 'CProcessInfo::GetVideoBufferManager()' \
    'CVideoBufferManager::Get(' 'CVideoBufferManager::ReleasePools()' 'CVideoBufferPoolSysMem::Return(int)' \
    'CServiceBroker::GetCPUInfo()' 'CServiceBroker::RegisterCPUInfo(' 'pp_postprocess' 'pp_get_context' \
    'pp_get_mode_by_name_and_quality' 'pp_free_mode' 'pp_free_context'; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null || { echo "Simbolo assente: $symbol"; exit 1; }
done
# GCC ha incorporato Dispose e SetParams nel TU originale; le copie
# out-of-line sono scartate dal gc-sections. Verificare anche sezioni
# compilate nel map e i reali destructor/Reset/pp_free sopra, non stub.
for section in '.text._ZN17CDVDVideoPPFFmpeg7DisposeEv' '.text._ZN12VideoPicture9SetParamsERKS_'; do
    grep -F "$section" "$out/kodi-postproc-gate.map" >/dev/null || { echo "Sezione originale assente: $section"; exit 1; }
done
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    if grep -Fxq 'cache_eligible=true' "$work/postproc-output.txt"; then
        printf 'postproc_cache_eligible=true\n' >> "$GITHUB_OUTPUT"
    fi
    if grep -Fxq 'cache_eligible=true' "$work/log-output.txt"; then
        printf 'log_cache_eligible=true\n' >> "$GITHUB_OUTPUT"
    fi
fi
echo "KODI_WIIU_KODI_POSTPROC_BUILD_PASS (native execution not tested)"
