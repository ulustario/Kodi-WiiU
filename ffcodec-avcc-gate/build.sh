#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
if [[ $# != 2 ]]; then
    echo "Uso: bash ffcodec-avcc-gate/build.sh <work-dir> <artifact-dir>" >&2
    exit 2
fi
mkdir -p "$1" "$2"
work="$(cd "$1" && pwd -P)"
out="$(cd "$2" && pwd -P)"
prefix="$repo/build/ffcodec-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
# Test C host indipendente della sola misura/repack; nessun decoder simulato.
cc -std=c11 -O2 -Wall -Wextra -Werror \
    -I"$root/source" -I"$repo/ffmpeg-gate/source" -I"$repo/h264-gate/source" \
    "$root/tests/fixture_test.c" -o "$work/fixture_host_test"
"$work/fixture_host_test"
# Riusa integralmente il validatore FFCodec già provato. Se cache valida,
# non ricostruisce libavcodec/libavutil; ricompila solo il piccolo RPX baseline.
# Se manca/è invalida, ricostruisce esplicitamente le librerie del medesimo pin.
mkdir -p "$work/baseline-proof"
bash "$repo/ffcodec-gate/build.sh" "$repo/build/ffcodec-work" "$prefix" "$work/baseline-proof"
cp "$work/baseline-proof/"{ffmpeg-identity.txt,installed.sha256,config.h,config_components.h,COPYING.LGPLv2.1,target-archive-headers.txt} "$out/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DFFMPEG_PREFIX="$prefix" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-ffcodec-avcc-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-ffcodec-avcc-gate.wuhb"
cp "$work/gate/ffcodec-avcc-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-ffcodec-avcc-gate.rpx kodi-wiiu-ffcodec-avcc-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
echo "KODI_WIIU_AVCC_BUILD_PASS (native execution not tested)"
