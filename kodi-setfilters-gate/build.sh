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
python3 -B "$repo/kodi-buffer-gate/stage_original.py" "$src" "$work/staged"
python3 -B "$repo/kodi-picture-gate/stage_picture.py" "$src" "$work/staged"
python3 -B "$repo/kodi-codec-state-gate/stage_state.py" "$src" "$work/staged"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
python3 -B "$repo/kodi-adddata-gate/stage_adddata.py" "$src" "$work/staged"
python3 -B "$repo/kodi-filter-core-gate/stage_filter_core.py" "$src" "$work/staged"
python3 -B "$root/stage_setfilters.py" "$src" "$work/staged"
cp "$work/staged/"{source-proof.txt,picture-source-proof.txt,codec-state-source-proof.txt,clog-source-proof.txt,adddata-source-proof.txt,filter-core-source-proof.txt,setfilters-source-proof.txt} "$out/"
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
cp "${output_files[1]}" "$out/kodi-wiiu-setfilters-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-setfilters-gate.wuhb"
cp "$work/gate/kodi-setfilters-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-setfilters-gate.rpx kodi-wiiu-setfilters-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CDVDVideoCodecFFmpeg::FilterOpen(' 'CDVDVideoCodecFFmpeg::FilterProcess(' 'CDVDVideoCodecFFmpeg::FilterClose()' \
    'CProcessInfo::SetVideoDeintMethod(' 'CProcessInfo::GetVideoDeintMethod[abi:cxx11]()' \
    'CDataCacheCore::SetVideoDeintMethod(' 'CDataCacheCore::GetVideoDeintMethod[abi:cxx11]()' \
    'CServiceBroker::CreateLogging()' 'CDVDVideoCodecFFmpeg::SetFilters()' 'CVideoSettings::CVideoSettings()' 'CVideoSettings::operator!=' \
    'CProcessInfo::SetSwDeinterlacingMethods()' 'CProcessInfo::GetVideoSettings()' 'CProcessInfo::SetVideoSettings(' \
    'CProcessInfo::UpdateRenderInfo(' 'CProcessInfo::UpdateDeinterlacingMethods(' 'CProcessInfo::Supports(' 'CDataCacheCore::IsVideoInterlaced()' 'avfilter_graph_parse_ptr' 'av_buffersrc_add_frame' 'av_buffersink_get_frame'; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    if grep -Fxq 'cache_eligible=true' "$work/filter-output.txt"; then
        printf 'filter_cache_eligible=true\n' >> "$GITHUB_OUTPUT"
    fi
    if grep -Fxq 'cache_eligible=true' "$work/log-output.txt"; then
        printf 'log_cache_eligible=true\n' >> "$GITHUB_OUTPUT"
    fi
fi
echo "KODI_WIIU_SET_FILTERS_BUILD_PASS (native execution not tested)"
