#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 2 ]];mkdir -p "$1" "$2";work="$(realpath "$1")";out="$(realpath "$2")"
python3 -B "$repo/kodi-local-file-playback-gate/generate_fixtures.py" "$repo/ffcodec-mp4-gate/source/fixture_mp4.h" "$work/fixture"
c++ -std=c++17 -O2 -Wall -Wextra -Werror "$root/source/main.cpp" -o "$work/host-boundary"
"$work/host-boundary" "$work/fixture" | tee "$out/host.log"
grep -Fx 'KODI_WIIU_VFS_BOUNDARY_PASS rc=0' "$out/host.log"
[[ ! -e "$work/fixture/wiiu-vfs-boundary.dir" ]]
mkdir "$work/fixture/wiiu-vfs-boundary.dir";printf untouched > "$work/fixture/wiiu-vfs-boundary.dir/existing"
if "$work/host-boundary" "$work/fixture" > "$out/collision.log" 2>&1;then exit 1;fi
grep -F 'KODI_WIIU_VFS_BOUNDARY_FAIL stage=mkdir_exclusive' "$out/collision.log"
[[ "$(cat "$work/fixture/wiiu-vfs-boundary.dir/existing")" == untouched ]]
rm "$work/fixture/wiiu-vfs-boundary.dir/existing";rmdir "$work/fixture/wiiu-vfs-boundary.dir"
echo 'KODI_WIIU_VFS_BOUNDARY_HOST_PASS'
