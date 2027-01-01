#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3";work="$(cd "$2" && pwd -P)";out="$(cd "$3" && pwd -P)"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]];then [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]];fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == a3a448d26b8d560a65655dab2cd122994dc4e146 ]]
python3 -B "$root/stage.py" "$src" "$work/staged"
cp "$work/staged/visible-source-proof.txt" "$out/"
cp "$src/LICENSE.md" "$out/Kodi-LICENSE.md";cp "$src/LICENSES/GPL-2.0-or-later" "$out/Kodi-GPL-2.0-or-later"
g++ -std=c++17 -Wall -Wextra -Werror -Wno-unused-parameter -I"$src/xbmc/guilib" -I"$src/xbmc" \
 "$work/staged/visible_original.cpp" "$work/staged/color_original.cpp" "$root/source/main.cpp" -o "$work/visible-host"
"$work/visible-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DKODI_SOURCE="$src" -DKODI_STAGE="$work/staged" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-visible-effect-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-visible-effect-gate.wuhb"
cp "$work/gate/gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-visible-effect-gate.rpx kodi-wiiu-visible-effect-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CAnimation::Animate' 'CAnimation::RenderAnimation' 'CAnimation::CreateFader' 'CAnimation::operator=' 'CAnimation::ApplyAnimation' 'CScroller::ScrollTo' 'CScroller::Update' 'CAnimEffect::Calculate' 'CFadeEffect::ApplyEffect' 'UTILS::COLOR::ConvertToFloats';do
 grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
echo "KODI_WIIU_VISIBLE_EFFECT_BUILD_PASS (native execution not tested; known defects reproduced)"
