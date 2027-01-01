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
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
mkdir -p "$work/staged"
python3 -B "$repo/kodi-extradata-gate/stage_extradata.py" "$src" "$work/staged"
python3 -B "$root/stage_streaminfo.py" "$src" "$work/staged"
cp "$work/staged/"{extradata-source-proof.txt,streaminfo-source-proof.txt} "$out/"
: > "$work/filter-output.txt"
GITHUB_OUTPUT="$work/filter-output.txt" bash "$repo/ffmpeg-filter-gate/build.sh" "$work/filter-work" "$ffprefix" "$work/filter-proof"
mkdir -p "$out/ffmpeg"
cp "$work/filter-proof/"{ffmpeg-identity.txt,installed.sha256,config.h,config_components.h,COPYING.LGPLv2.1,target-archive-headers.txt} "$out/ffmpeg/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DFFMPEG_PREFIX="$ffprefix" -DKODI_STAGE="$work/staged" \
    -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-streaminfo-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-streaminfo-gate.wuhb"
cp "$work/gate/kodi-streaminfo-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-streaminfo-gate.rpx kodi-wiiu-streaminfo-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CDVDStreamInfo::Clear()' 'CDVDStreamInfo::Equal(CDVDStreamInfo const&' 'CDVDStreamInfo::Assign(CDVDStreamInfo const&' 'FFmpegExtraData::operator=' av_mallocz av_free; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    if grep -Fxq 'cache_eligible=true' "$work/filter-output.txt"; then
        printf 'filter_cache_eligible=true\n' >> "$GITHUB_OUTPUT"
    fi
fi
echo "KODI_WIIU_STREAMINFO_NATIVE_BUILD_PASS (native execution not tested)"
