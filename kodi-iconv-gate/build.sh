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
prefix="$repo/build/kodi-iconv-prefix";mkdir -p "$out/iconv"
: > "$work/iconv-output.txt"
GITHUB_OUTPUT="$work/iconv-output.txt" bash "$root/build_iconv_prefix.sh" "$src" "$work/iconv-work" "$prefix" "$out/iconv"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DICONV_PREFIX="$prefix" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-iconv-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-iconv-gate.wuhb"
cp "$work/gate/kodi-iconv-gate.map" "$out/"
(cd "$out" && sha256sum *.rpx *.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"$DEVKITPPC/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in libiconv_open libiconv libiconv_close _libiconv_version; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null || { echo "Simbolo assente: $symbol";exit 1; }
done
if [[ -n "${GITHUB_OUTPUT:-}" ]] && grep -Fxq 'cache_eligible=true' "$work/iconv-output.txt";then printf 'cache_eligible=true\n' >> "$GITHUB_OUTPUT";fi
echo "KODI_WIIU_ICONV_NATIVE_BUILD_PASS (native execution not tested)"
