#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)";out="$(cd "$3" && pwd -P)"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
python3 -B "$root/stage_utf8.py" "$src" "$work/staged"
cp "$work/staged/utf8-f0-source-proof.txt" "$out/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DKODI_SOURCE="$src" -DKODI_STAGE="$work/staged" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
for variant in original corrected;do
 mapfile -t output_files < "$work/gate/$variant-files.txt"
 [[ "${#output_files[@]}" -eq 3 ]]
 python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/$variant-format-report.txt"
 cp "${output_files[1]}" "$out/kodi-wiiu-utf8-f0-$variant.rpx"
 cp "${output_files[2]}" "$out/kodi-wiiu-utf8-f0-$variant.wuhb"
 cp "$work/gate/kodi-wiiu-utf8-f0-$variant.map" "$out/"
 "$DEVKITPPC/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/$variant-linked-symbols.txt"
 grep -F 'CUtf8Utils::checkStrForUtf8(' "$out/$variant-linked-symbols.txt" >/dev/null
done
(cd "$out" && sha256sum *.rpx *.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
echo "KODI_WIIU_UTF8_F0_NATIVE_BUILD_PASS (native execution not tested)"
