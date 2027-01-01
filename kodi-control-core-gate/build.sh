#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3";work="$(cd "$2" && pwd -P)";out="$(cd "$3" && pwd -P)"
prefix="$repo/build/kodi-platform-log-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]];then [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]];fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == a3a448d26b8d560a65655dab2cd122994dc4e146 ]]
for pair in 'kodi-input-action-gate/stage.py:fb65126d8a1727fd7709d8d2f6435a4510266c05' 'kodi-gui-action-gate/stage.py:cd340881656f1a647c19a02fb94bd40265f9aa9e' 'kodi-visible-effect-gate/stage.py:717272366b77268145ab91ff5e7962e9e7525318' 'kodi-clog-gate/stage_clog.py:ee0c376defd8b6b61d65d48b0405b5a6ca82cb27' 'gate-gl/original_graphic_context.py:068a365959ffcbcde53044c8bf39766598533b51';do
 [[ "$(git -c safe.directory="$repo" -C "$repo" hash-object "${pair%:*}")" == "${pair#*:}" ]]
done
python3 -B "$root/stage.py" "$src" "$work/control"
python3 -B "$repo/kodi-input-action-gate/stage.py" "$src" "$work/input"
python3 -B "$repo/kodi-gui-action-gate/stage.py" "$src" "$work/action"
python3 -B "$repo/kodi-visible-effect-gate/stage.py" "$src" "$work/visible"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/log"
# Solo header del context reale (nessuna istanza o backend grafico fittizio).
GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$src" python3 -B "$repo/gate-gl/original_graphic_context.py" "$src" "$work/graphic" "$out/graphic-original.sha256" "$out/graphic-staged.sha256"
cp "$work/control/control-source-proof.txt" "$work/input/input-source-proof.txt" "$work/action/gui-action-source-proof.txt" "$work/visible/visible-source-proof.txt" "$work/log/clog-source-proof.txt" "$out/"
bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/prior-work" "$work/prior-proof"
cp "$work/prior-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/"
g++ -std=c++17 -Wall -Wextra -Werror -Wno-unused-parameter -pthread -DTARGET_POSIX -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS \
 -I"$root/source" -I"$work/control" -I"$repo/kodi-gui-action-gate/source" -I"$work/log" -I"$work/graphic" -I"$src/xbmc/input/actions" -I"$src/xbmc/guilib" -I"$src/xbmc" -isystem "$prefix/include" \
 "$work/control/"*.cpp "$work/input/"*.cpp "$work/action/"*.cpp "$work/visible/"*.cpp "$work/log/kodi_clog_original.cpp" "$src/xbmc/interfaces/info/InfoBool.cpp" "$src/xbmc/input/actions/Action.cpp" "$src/xbmc/input/keyboard/Key.cpp" "$repo/kodi-gui-action-gate/source/gui_action_dispatch.cpp" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" "$root/source/"*.cpp -o "$work/control-host"
"$work/control-host" | tee "$out/host.log"
ulimit -c 0
for mode in --no-graphics --no-condition;do
 set +e
 "$work/control-host" "$mode" > "$out/fail-closed-${mode#--}.log" 2>&1
 rc=$?
 set -e
 [[ "$rc" == 134 ]]
 echo "KODI_CONTROL_CORE_BOUNDARY_FAIL_CLOSED $mode rc=$rc"
done
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DLOG_PREFIX="$prefix" -DKODI_SOURCE="$src" -DINPUT_STAGE="$work/input" -DACTION_STAGE="$work/action" -DCONTROL_STAGE="$work/control" -DVISIBLE_STAGE="$work/visible" -DLOG_STAGE="$work/log" -DGRAPHIC_STAGE="$work/graphic" \
 -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-control-core-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-control-core-gate.wuhb"
cp "$work/gate/gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-control-core-gate.rpx kodi-wiiu-control-core-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CGUIControl::OnAction' 'CGUIControl::OnMessage' 'CGUIControl::SendMouseEvent' 'CGUIControl::Navigate' 'CGUIControl::SetFocus' 'CGUIControl::CanFocus' 'CGUIControl::SetVisible' 'CGUIControl::SetPosition' 'CGUIAction::ExecuteActions' 'CAnimation::CheckCondition' 'CGUIMessage::CGUIMessage' 'CGUIInfoBool::Parse';do
 grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
echo "KODI_WIIU_CONTROL_CORE_BUILD_PASS (native execution not tested)"
