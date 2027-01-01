#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$root/../.." && pwd)"
src="$(realpath "$1")";gx="$(realpath "$2")";build="$(realpath "$3")"
work="$build/local-bundle-work"
stage="$build/texture-source"
common=(-std=c++17 -Wall -Wextra -Werror -DTARGET_POSIX -DHAS_GL -DTARGET_WIIU -I"$root" -isystem "$stage" -isystem "$build/graphic-context-source" -isystem "$build/real-shader-source" -isystem "$build/shader-class-source" -isystem "$build/matrix-source" -isystem "$src/xbmc" -I"$repo/gate-gl/source" -I"$gx/include" -I"$work/host-prefix/include" -isystem "$work/fmt/include" -isystem "$work/spdlog/include")
g++ "${common[@]}" -fsyntax-only "$stage/guilib/TextureBundleXBT.cpp" "$root/bundle_probe.cpp" -I"$repo/kodi-xbt-gate/source" -I"$repo/kodi-xbt-unpack-gate/source" -I"$repo/kodi-xbt-manager-gate/source"
g++ -std=c++17 -Wall -Wextra -Werror -I"$stage" -I"$root" "$stage/guilib/XBTF.cpp" "$root/layout_host.cpp" -o "$work/layout-host"
"$work/layout-host"
g++ "${common[@]}" -O2 -ffunction-sections -fdata-sections -Wl,--gc-sections -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL "$stage/guilib/TextureBundleXBT.cpp" "$stage/guilib/XBTF.cpp" "$stage/guilib/XBTFReader.cpp" "$stage/bundle-string-utils.cpp" "$stage/manager-string-utils.cpp" "$root/fixture_host.cpp" -o "$work/fixture-host"
"$work/fixture-host" "$work/content/xbt-fixtures"
