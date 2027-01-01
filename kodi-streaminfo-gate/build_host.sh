#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)";out="$(cd "$3" && pwd -P)"
mkdir -p "$out/extradata-baseline" "$work/staged"
bash "$repo/kodi-extradata-gate/build_host.sh" "$src" "$work/prior" "$out/extradata-baseline"
mapfile -t roots < <(find "$work/prior" -maxdepth 1 -type d -name 'ffmpeg.*')
[[ "${#roots[@]}" == 1 ]];ffprefix="$work/prior/ffmpeg-install"
sha256sum -c "$out/extradata-baseline/ffmpeg-host-sha256.txt"
python3 -B "$root/stage_streaminfo.py" "$src" "$work/staged"
cp "$work/staged/streaminfo-source-proof.txt" "$out/"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections \
 -I"$work/staged" -I"$work/prior/staged" -isystem "$ffprefix/include" -isystem "${roots[0]}/source" \
 "$work/staged/kodi_streaminfo_original.cpp" "$work/prior/staged/kodi_extradata_original.cpp" "$root/source/main.cpp" \
 "$ffprefix/lib/libavutil.a" -lm -pthread -Wl,--gc-sections,-Map,"$out/streaminfo-host.map" -o "$work/streaminfo-host"
nm -C "$work/streaminfo-host" > "$out/streaminfo-host-symbols.txt"
for symbol in 'CDVDStreamInfo::Clear()' 'CDVDStreamInfo::Equal(CDVDStreamInfo const&' 'CDVDStreamInfo::Assign(CDVDStreamInfo const&' 'FFmpegExtraData::operator=' av_mallocz av_free;do
 grep -F "$symbol" "$out/streaminfo-host-symbols.txt" >/dev/null
done
"$work/streaminfo-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
