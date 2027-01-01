#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
[[ $# == 3 ]]
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)";repo="$(cd "$root/.." && pwd -P)"
src="$(cd "$1" && pwd -P)";gx="$(cd "$2" && pwd -P)";build="$(cd "$3" && pwd -P)"
work="$build/gui-image-stage";proof="$build/gui-image-proof";prefix="$repo/build/kodi-platform-log-prefix"
flags=(-std=c++17 -Wall -Wextra -Werror -Wno-unused-parameter -DHAS_GL -DTARGET_WIIU -DTARGET_POSIX -DKODI_GUI_BATCH_GATE -DKODI_XBT_LOCAL_ONLY)
includes=(-I"$build/gui-batch-source" -I"$build/gui-batch-source/guilib" -I"$build/graphic-context-source" -I"$build/graphic-context-source/windowing" -I"$build/texture-source"
 -I"$build/real-shader-source" -I"$build/shader-class-source" -I"$build/matrix-source" -I"$work/touch" -I"$work/touch/input/touch/generic"
 -I"$work/control" -I"$repo/kodi-control-core-gate/source" -I"$repo/kodi-control-graphics-gate/source" -I"$repo/kodi-gui-action-gate/source" -I"$repo/kodi-image-label-gate/source"
 -I"$repo/kodi-touch-keymap-gate/source" -I"$repo/kodi-vpad-touch-gate/source" -I"$repo/gate0/source" -I"$root/source" -I"$root/gui-control-local" -I"$root/gui-manager-local" -I"$root/gui-image-local"
 -I"$src/xbmc/input/actions" -I"$src/xbmc/guilib" -I"$src/xbmc" -I"$gx/include" -isystem "$prefix/include" -isystem "$repo/build/kodi-settings-xml-prefix/include")
"${CXX_FOR_BUILD:-g++}" "${flags[@]}" -DSPDLOG_FMT_EXTERNAL "${includes[@]}" -fsyntax-only "$work/image/GUIImage-original.cpp" "$work/image/GUITexture-image-original.cpp" "$root/gui-image-local/screen.cpp"
echo "KODI_IMAGE_UI_HOST_SYNTAX_PASS (no graphics execution)"
# Prova CPU del vero context/projection e dei metodi base. Nessun GL fittizio.
"${CXX_FOR_BUILD:-g++}" "${flags[@]}" "${includes[@]}" -pthread -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS \
 "$work/graphics/"*.cpp "$work/control/"*.cpp "$work/input/"*.cpp "$work/action/"*.cpp "$work/visible/"*.cpp \
 "$build/texture-source/kodi_clog_original.cpp" "$src/xbmc/interfaces/info/InfoBool.cpp" "$src/xbmc/input/actions/Action.cpp" "$src/xbmc/input/keyboard/Key.cpp" \
 "$repo/kodi-gui-action-gate/source/gui_action_dispatch.cpp" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" "$repo/kodi-control-core-gate/source/control_boundary.cpp" "$repo/kodi-control-graphics-gate/source/"*.cpp \
 "$build/graphic-context-source/windowing/GraphicContext.cpp" "$build/graphic-context-source/windowing/Resolution.cpp" "$build/graphic-context-source/platform/posix/threads/RecursiveMutex.cpp" "$build/matrix-source/rendering/MatrixGL.cpp" \
 -o "$build/control-graphics-host"
"$build/control-graphics-host" | tee "$proof/graphics-host.log"
ulimit -c 0
for mode in --camera --stereo;do
 set +e;"$build/control-graphics-host" "$mode" > "$proof/fail-closed-${mode#--}.log" 2>&1;rc=$?;set -e
 [[ "$rc" == 134 ]];echo "KODI_CONTROL_GRAPHICS_BOUNDARY_FAIL_CLOSED $mode rc=$rc"
done
python3 -B "$root/gui-image-local/oracle.py" --host "$proof/graphics-host.log"
python3 -B "$root/gui-image-local/oracle.py" --self-test
