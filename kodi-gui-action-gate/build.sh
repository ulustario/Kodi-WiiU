#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)";out="$(cd "$3" && pwd -P)"
prefix="$repo/build/kodi-platform-log-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]];then [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]];fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == a3a448d26b8d560a65655dab2cd122994dc4e146 ]]
python3 -B "$root/stage.py" "$src" "$work/action-stage"
cp "$work/action-stage/gui-action-source-proof.txt" "$out/"
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-input-action-gate/stage.py)" == fb65126d8a1727fd7709d8d2f6435a4510266c05 ]]
python3 -B "$repo/kodi-input-action-gate/stage.py" "$src" "$work/input-stage"
cp "$work/input-stage/input-source-proof.txt" "$out/"
bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/prior-work" "$work/prior-proof"
cp "$work/prior-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/"
# Host uses only portable headers from exact native installed prefix, not PPC archives.
g++ -std=c++17 -Wall -Wextra -Werror -I"$root/source" -I"$src/xbmc" -I"$src/xbmc/guilib" -isystem "$prefix/include" \
 "$work/action-stage/GUIAction-native.cpp" "$work/action-stage/integer_original.cpp" "$work/input-stage/GUIMessage-native.cpp" "$root/source/"*.cpp -o "$work/gui-action-host"
"$work/gui-action-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DLOG_PREFIX="$prefix" -DKODI_SOURCE="$src" -DACTION_STAGE="$work/action-stage" -DINPUT_STAGE="$work/input-stage" \
 -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-gui-action-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-gui-action-gate.wuhb"
cp "$work/gate/gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-gui-action-gate.rpx kodi-wiiu-gui-action-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CGUIAction::ExecuteActions' 'CGUIAction::GetNavigation' 'CGUIAction::SetNavigation' 'CGUIAction::HasActionsMeetingCondition' 'CGUIAction::Append' 'CGUIAction::Reset' 'CGUIMessage::SetStringParam' 'kodi_gui_action::Evaluate' 'kodi_gui_action::Send' 'StringUtils::IsInteger';do
 grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
echo "KODI_WIIU_GUI_ACTION_BUILD_PASS (native execution not tested)"
