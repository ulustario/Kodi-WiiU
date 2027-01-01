#!/usr/bin/env bash
set -euo pipefail
kodi="$(realpath "$1")"
smb="$(realpath "$2")"
out="$(realpath -m "$3")"
here="$(cd "$(dirname "$0")" && pwd)"
test "$(git -C "$kodi" rev-parse HEAD)" = a3a448d26b8d560a65655dab2cd122994dc4e146
test "$(git -C "$smb" rev-parse HEAD)" = 62a861a043fadb69ee375464efb17e94099f8f76
mkdir -p "$out"
flags=(-std=c++17 -Wall -Wextra -Werror -isystem "$kodi/xbmc/addons/kodi-dev-kit/include" -isystem "$smb/include")
g++ "${flags[@]}" -O2 "$here/test.cpp" -o "$out/offline"
"$out/offline"
g++ "${flags[@]}" -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all "$here/test.cpp" -o "$out/offline-san"
ASAN_OPTIONS=detect_leaks=0 "$out/offline-san"
if nm -u "$out/offline" | grep -E 'smb2_|socket|connect|send|recv'; then exit 1; fi
