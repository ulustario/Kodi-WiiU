#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 2 ]]
mkdir -p "$1" "$2";work="$(cd "$1" && pwd -P)";out="$(cd "$2" && pwd -P)"
python3 -B "$repo/kodi-local-file-playback-gate/generate_fixtures.py" "$repo/ffcodec-mp4-gate/source/fixture_mp4.h" "$work/fixture"
c++ -std=c++17 -O2 -Wall -Wextra -Werror "$root/source/abi_probe.cpp" -o "$work/host-abi"
"$work/host-abi"
c++ -std=c++17 -O2 -Wall -Wextra -Werror "$root/source/main.cpp" -o "$work/host-vfs"
"$work/host-vfs" "$work/fixture" | tee "$out/host.log"
grep -Fx 'KODI_WIIU_VFS_PASS rc=0' "$out/host.log"
[[ ! -e "$work/fixture/wiiu-vfs-probe.dir" ]]
mkdir -p "$work/negative";printf bogus > "$work/negative/sample.mp4"
if "$work/host-vfs" "$work/negative" > "$out/negative.log" 2>&1;then exit 1;fi
grep -Fx 'KODI_WIIU_VFS_FAIL rc=1' "$out/negative.log"
[[ ! -e "$work/negative/wiiu-vfs-probe.dir" ]]
mkdir -p "$work/fixture/wiiu-vfs-probe.dir"
printf untouched > "$work/fixture/wiiu-vfs-probe.dir/existing"
if "$work/host-vfs" "$work/fixture" > "$out/collision.log" 2>&1;then exit 1;fi
grep -F 'KODI_WIIU_VFS_FAIL stage=mkdir_exclusive' "$out/collision.log"
[[ "$(cat "$work/fixture/wiiu-vfs-probe.dir/existing")" == untouched ]]
rm "$work/fixture/wiiu-vfs-probe.dir/existing"
rmdir "$work/fixture/wiiu-vfs-probe.dir"
echo 'KODI_WIIU_VFS_HOST_PASS'
