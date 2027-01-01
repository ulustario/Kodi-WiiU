#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)";out="$(cd "$3" && pwd -P)"
mkdir -p "$out/original-baseline" "$work/staged"
# Ricostruire una sola volta la libavutil host esatta, e rieseguire la baseline.
bash "$repo/kodi-extradata-gate/build_host.sh" "$src" "$work/prior" "$out/original-baseline"
mapfile -t roots < <(find "$work/prior" -maxdepth 1 -type d -name 'ffmpeg.*')
[[ "${#roots[@]}" == 1 ]]
ffprefix="$work/prior/ffmpeg-install"
# Il parser usa header e archivio dello stesso upstream, già verificati.
sha256sum -c "$out/original-baseline/ffmpeg-host-sha256.txt"
python3 -B "$root/stage_padding.py" "$src" "$work/staged"
cp "$work/staged/padding-source-proof.txt" "$out/"
cp "$work/staged/original/extradata-source-proof.txt" "$out/original-source-proof.txt"
for variant in original corrected;do
    flag=0;[[ "$variant" != corrected ]] || flag=1
    g++ -std=c++17 -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -DPADDING_CORRECTED="$flag" \
     -I"$work/staged/$variant" -isystem "$ffprefix/include" -isystem "${roots[0]}/source" \
     "$work/staged/$variant/kodi_extradata_original.cpp" "$root/source/main.cpp" \
     "$ffprefix/lib/libavutil.a" -lm -pthread -Wl,--gc-sections,-Map,"$out/$variant.map" -o "$work/$variant"
    nm -C "$work/$variant" > "$out/$variant-symbols.txt"
    for symbol in 'FFmpegExtraData::operator=(' av_mallocz av_free;do grep -F "$symbol" "$out/$variant-symbols.txt" >/dev/null;done
    "$work/$variant" | tee "$out/$variant.log"
done
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/original.log" "$out/corrected.log"
