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
xmlprefix="$repo/build/kodi-settings-xml-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]];then [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]];fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == a3a448d26b8d560a65655dab2cd122994dc4e146 ]]
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-vpad-touch-gate/stage.py)" == b12ac575f66178b96e1bfe06707325b0591a1852 ]]
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-settings-gate/build_xml_prefix.sh)" == 6ddcbf37f7720a54742413b997f9183211161e6f ]]
python3 -B "$repo/kodi-vpad-touch-gate/stage.py" "$src" "$work/touch-stage"
python3 -B "$root/stage.py" "$src" "$work/keymap-stage"
cp "$work/keymap-stage/keymap-source-proof.txt" "$out/"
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
GITHUB_OUTPUT="$work/xml-output.txt" bash "$repo/kodi-settings-gate/build_xml_prefix.sh" wiiu "$src" "$work/xml-work" "$xmlprefix" "$out/xml"
# Host: stesso archivio upstream tinyxml2, non la libreria PPC. Nessuna cache nuova.
xmlsha=9c5ce8131984690df302ca3e32314573b137180ed522c92fd631692979c942372a28f697fdb3d5e56bcf2d3dc596262b724d088153f3e1d721c9536f2a883367
grep -Fxq "SHA512=$xmlsha" "$src/tools/depends/target/tinyxml2/TINYXML2-VERSION"
mkdir -p "$work/xml-host"
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/tinyxml2-9.0.0.tar.gz -o "$work/xml-host.tar.gz"
printf '%s  %s\n' "$xmlsha" "$work/xml-host.tar.gz" | sha512sum -c
tar -xzf "$work/xml-host.tar.gz" --strip-components=1 -C "$work/xml-host"
# Host uses only portable headers from exact native installed log prefix, not PPC archives.
g++ -std=c++17 -Wall -Wextra -Werror -Wno-unused-parameter -pthread -DTARGET_POSIX -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS \
 -I"$root/source" -I"$work/touch-stage" -I"$work/touch-stage/guilib" -I"$work/touch-stage/input/touch/generic" -I"$work/critical-stage" -I"$work/log-stage" -I"$repo/gate0/source" -I"$repo/kodi-vpad-touch-gate/source" -I"$src/xbmc/input/actions" -I"$src/xbmc/input/keymaps/touch" -isystem "$src/xbmc" -isystem "$prefix/include" -isystem "$work/xml-host" \
 "$work/keymap-stage/"*.cpp "$root/source/"*.cpp "$work/xml-host/tinyxml2.cpp" "$src/xbmc/input/actions/Action.cpp" "$src/xbmc/input/keyboard/Key.cpp" "$work/input-stage/"*.cpp \
 "$work/touch-stage/input/touch/generic/"*.cpp "$work/touch-stage/input/touch/ITouchInputHandling.cpp" "$work/touch-stage/utils/Vector.cpp" "$repo/kodi-vpad-touch-gate/source/touch_dispatch.cpp" "$repo/kodi-vpad-touch-gate/source/bridge.cpp" "$work/log-stage/kodi_clog_original.cpp" "$work/critical-stage/platform/posix/threads/RecursiveMutex.cpp" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" -o "$work/keymap-host"
"$work/keymap-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DLOG_PREFIX="$prefix" -DKODI_SOURCE="$src" -DKODI_STAGE="$work/log-stage" -DXML_PREFIX="$xmlprefix" -DKEYMAP_STAGE="$work/keymap-stage" -DTOUCH_STAGE="$work/touch-stage" -DCRITICAL_STAGE="$work/critical-stage" -DINPUT_STAGE="$work/input-stage" \
 -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-touch-keymap-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-touch-keymap-gate.wuhb"
cp "$work/gate/gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-touch-keymap-gate.rpx kodi-wiiu-touch-keymap-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CGenericTouchInputHandler::HandleTouchInput' 'CGenericTouchActionHandler::OnTap' 'kodi_vpad_touch::Bridge::Sample' 'CWindowTranslator::GetVirtualWindow' 'CWindowTranslator::GetFallbackWindow' 'CTouchTranslator::MapActions' 'CTouchTranslator::TranslateTouchAction' 'kodi_touch_route::RouteTouch' 'CAction::CAction' 'tinyxml2::XMLDocument::Parse' 'OSInitMutex' 'OSLockMutex' 'OSUnlockMutex' 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()';do
 grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
echo "KODI_WIIU_TOUCH_KEYMAP_BUILD_PASS (native execution not tested)"
