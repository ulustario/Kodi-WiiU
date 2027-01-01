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
python3 -B "$root/stage.py" "$src" "$work/touch-stage"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/log-stage"
cp "$work/touch-stage/touch-source-proof.txt" "$out/"
# I confini già verificati restano identici e non si duplicano.
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object gate0/source/touch_state.h)" == 099b1b79f5bd8e7317d7eea84ba7c54560c15d54 ]]
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-critical-gate/stage_critical.py)" == 91bf5c43d1562cf662297bad04af479a41c1e98c ]]
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-critical-gate/source/wiiu_recursive_mutex.h)" == e056000a8729cf191fc23efbf504f9844661a411 ]]
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-input-action-gate/stage.py)" == fb65126d8a1727fd7709d8d2f6435a4510266c05 ]]
python3 -B "$repo/kodi-critical-gate/stage_critical.py" "$src" "$work/critical-stage" "$out/critical-source-proof.txt"
cp "$repo/kodi-critical-gate/source/wiiu_recursive_mutex.h" "$work/critical-stage/"
python3 -B "$repo/kodi-input-action-gate/stage.py" "$src" "$work/input-stage"
cp "$work/input-stage/input-source-proof.txt" "$out/"
sha256sum "$repo/gate0/source/touch_state.h" "$repo/kodi-critical-gate/source/wiiu_recursive_mutex.h" "$repo/kodi-input-action-gate/stage.py" > "$out/reused-provider-proof.txt"
cp "$work/log-stage/clog-source-proof.txt" "$out/"
bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/prior-work" "$work/prior-proof"
cp "$work/prior-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/"
# Host uses only portable headers from exact native installed prefix, not PPC archives.
g++ -std=c++17 -Wall -Wextra -Werror -Wno-unused-parameter -pthread -DTARGET_POSIX -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS \
 -I"$root/source" -I"$work/touch-stage" -I"$work/touch-stage/guilib" -I"$work/touch-stage/input/touch/generic" -I"$work/critical-stage" -I"$work/log-stage" -I"$repo/gate0/source" -isystem "$src/xbmc" -isystem "$prefix/include" \
 "$work/touch-stage/input/touch/generic/"*.cpp "$work/touch-stage/input/touch/ITouchInputHandling.cpp" "$work/touch-stage/utils/Vector.cpp" "$work/input-stage/GUIMessage-native.cpp" "$root/source/"*.cpp "$work/log-stage/kodi_clog_original.cpp" "$work/critical-stage/platform/posix/threads/RecursiveMutex.cpp" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" -o "$work/touch-host"
"$work/touch-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DLOG_PREFIX="$prefix" -DKODI_SOURCE="$src" -DKODI_STAGE="$work/log-stage" -DTOUCH_STAGE="$work/touch-stage" -DCRITICAL_STAGE="$work/critical-stage" -DINPUT_STAGE="$work/input-stage" \
 -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-vpad-touch-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-vpad-touch-gate.wuhb"
cp "$work/gate/gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-vpad-touch-gate.rpx kodi-wiiu-vpad-touch-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CGenericTouchInputHandler::HandleTouchInput' 'CGenericTouchInputHandler::UpdateTouchPointer' 'CGenericTouchInputHandler::AdvanceHold' 'CGenericTouchActionHandler::OnTap' 'CGenericTouchActionHandler::OnLongPress' 'CGenericTouchActionHandler::OnSwipe' 'CGenericTouchActionHandler::OnTouchGesturePan' 'CGenericTouchSwipeDetector::OnTouchUp' 'kodi_vpad_touch::Bridge::Sample' 'kodi_vpad_touch::Poll' 'VPADRead' 'VPADGetTPCalibratedPointEx' 'OSInitMutex' 'OSLockMutex' 'OSUnlockMutex' 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()';do
 grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
echo "KODI_WIIU_VPAD_TOUCH_BUILD_PASS (native execution not tested)"
