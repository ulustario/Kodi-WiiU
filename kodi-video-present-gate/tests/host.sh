#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
[[ $# == 3 ]] || { echo 'Uso: host.sh checkout-Kodi work include-Khronos' >&2; exit 2; }
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
mkdir -p "$2";work="$(cd "$2" && pwd -P)"
python3 "$root/stage_video.py" "$1" "$work"
python3 - "$root/../ffcodec-mp4-gate/source/fixture_mp4.h" "$work/fixture.mp4" <<'PY'
import re, pathlib, sys
s=pathlib.Path(sys.argv[1]).read_text()
body=s.split('fixture_mp4[]={',1)[1].split('};',1)[0]
data=bytes(int(x,16) for x in re.findall(r'0x[0-9a-fA-F]+',body))
assert len(data)==10061
pathlib.Path(sys.argv[2]).write_bytes(data)
PY
ffmpeg -v error -i "$work/fixture.mp4" -an -pix_fmt yuv420p -f rawvideo -y "$work/fixture.yuv"
[[ $(wc -c < "$work/fixture.yuv") == 55296 ]]
"${CXX:-g++}" -std=c++17 -O2 -Wall -Wextra -Werror -I"$3" -I"$work" -I"$root/source" \
 -I"$root/../kodi-local-playback-gate/source" -I"$root/../ffmpeg-gate/source" \
 "$root/source/video_presenter.cpp" "$root/tests/host.cpp" -l:libGL.so.1 -l:libEGL.so.1 -o "$work/host"
EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 "$work/host" "$work/fixture.yuv"
