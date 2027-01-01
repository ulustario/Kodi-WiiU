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
python3 -B "$root/stage_padding.py" "$src" "$work/staged"
cp "$work/staged/padding-source-proof.txt" "$out/"
cp "$work/staged/original/extradata-source-proof.txt" "$out/original-source-proof.txt"
: > "$work/filter-output.txt"
GITHUB_OUTPUT="$work/filter-output.txt" bash "$repo/ffmpeg-filter-gate/build.sh" "$work/filter-work" "$ffprefix" "$work/filter-proof"
mkdir -p "$out/ffmpeg"
cp "$work/filter-proof/"{ffmpeg-identity.txt,installed.sha256,config.h,config_components.h,COPYING.LGPLv2.1,target-archive-headers.txt} "$out/ffmpeg/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DFFMPEG_PREFIX="$ffprefix" -DKODI_STAGE="$work/staged" \
    -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
for variant in original corrected;do
    mapfile -t output_files < "$work/gate/gate-files-$variant.txt"
    [[ "${#output_files[@]}" -eq 3 ]]
    python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/$variant-format-report.txt"
    cp "${output_files[1]}" "$out/kodi-wiiu-extradata-padding-$variant.rpx"
    cp "${output_files[2]}" "$out/kodi-wiiu-extradata-padding-$variant.wuhb"
    cp "$work/gate/$variant.map" "$out/"
    "${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/$variant-symbols.txt"
    for symbol in 'FFmpegExtraData::operator=(' av_mallocz av_free;do
        grep -F "$symbol" "$out/$variant-symbols.txt" >/dev/null
    done
done
(cd "$out" && sha256sum *.rpx *.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    if grep -Fxq 'cache_eligible=true' "$work/filter-output.txt"; then
        printf 'filter_cache_eligible=true\n' >> "$GITHUB_OUTPUT"
    fi
fi
echo "KODI_WIIU_EXTRADATA_PADDING_NATIVE_BUILD_PASS (native execution not tested)"
