#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$root/../.." && pwd)"
src="$(realpath "$1")";gx="$(realpath "$2")";build="$(realpath "$3")"
work="$build/local-bundle-work";stage="$build/texture-source";gui="$build/gui-batch-source";context="$build/graphic-context-source";proof="$build/gui-control-proof"
mkdir -p "$proof"
common=(-std=c++17 -DTARGET_POSIX -DHAS_GL -DTARGET_WIIU -DKODI_GUI_BATCH_GATE -I"$root" -isystem "$gui" -isystem "$stage" -isystem "$context" -isystem "$build/real-shader-source" -isystem "$build/shader-class-source" -isystem "$build/matrix-source" -I"$gx/include" -I"$repo/gate-gl/source")
g++ "${common[@]}" -Wall -Wextra -Werror -isystem "$src/xbmc" -I"$repo/gate-gl/gui-manager-local" -I"$repo/gate-gl/gui-image-local" -I"$repo/kodi-xbt-gate/source" -isystem "$work/fmt/include" -isystem "$work/spdlog/include" -fsyntax-only "$root/gui_control_probe.cpp" "$gui/guilib/GUITexture-local-control.cpp" "$root/gui_local_control.cpp"
python3 -B "$root/stage_anim.py" "$src" "$proof/anim-source"
g++ "${common[@]}" -Wall -Wextra -Werror -ffunction-sections -fdata-sections -Wl,--gc-sections "$proof/anim-source/animation_original.cpp" "$root/animation_host.cpp" "$gui/guilib/TextureManager.cpp" -o "$work/gui-control-animation-host"
"$work/gui-control-animation-host"
