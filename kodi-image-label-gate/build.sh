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
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-clog-gate/stage_clog.py)" == ee0c376defd8b6b61d65d48b0405b5a6ca82cb27 ]]
python3 -B "$root/stage.py" "$src" "$work/label"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/log"
cp "$work/label/label-source-proof.txt" "$work/log/clog-source-proof.txt" "$out/"
bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/prior-work" "$work/prior-proof"
cp "$work/prior-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/"
g++ -std=c++17 -Wall -Wextra -Werror -Wno-unused-parameter -pthread -DTARGET_POSIX -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS \
 -I"$root/source" -I"$work/log" -I"$src/xbmc" -isystem "$prefix/include" \
 "$work/label/"*.cpp "$work/log/kodi_clog_original.cpp" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" "$root/source/"*.cpp -o "$work/label-host"
"$work/label-host" | tee "$out/host.log"
ulimit -c 0;set +e
"$work/label-host" --no-info > "$out/fail-closed-no-info.log" 2>&1
rc=$?;set -e;[[ "$rc" == 134 ]]
echo "KODI_IMAGE_LABEL_BOUNDARY_FAIL_CLOSED --no-info rc=$rc"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DLOG_PREFIX="$prefix" -DKODI_SOURCE="$src" -DLABEL_STAGE="$work/label" -DLOG_STAGE="$work/log" \
 -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-image-label-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-image-label-gate.wuhb"
cp "$work/gate/gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-image-label-gate.rpx kodi-wiiu-image-label-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CGUIInfoLabel::Parse' 'CGUIInfoLabel::SetLabel' 'CGUIInfoLabel::GetLabel' 'CGUIInfoLabel::ReplaceSpecialKeywordReferences' 'CGUIInfoLabel::CInfoPortion::Get' 'StringUtils::FindEndBracket' 'StringUtils::Split';do
 grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
echo "KODI_WIIU_IMAGE_LABEL_BUILD_PASS (native execution not tested)"
