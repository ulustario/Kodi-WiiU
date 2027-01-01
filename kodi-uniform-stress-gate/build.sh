#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 5 ]] || { echo "Uso: $0 KODI GX2GL CAFEGLSL WORK OUT";exit 2; }
kodi="$(realpath "$1")";gx="$(realpath "$2")";cafe="$(realpath "$3")"
mkdir -p "$4" "$5";work="$(realpath "$4")";out="$(realpath "$5")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
export PATH="$DEVKITPPC/bin:$DEVKITPRO/portlibs/wiiu/bin:$DEVKITPRO/portlibs/ppc/bin:$PATH"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
for spec in "$kodi:a3a448d26b8d560a65655dab2cd122994dc4e146" "$gx:25fb14263e510e44e42ee523c5619dbfd0cd866e" "$cafe:fc444366ecf038914385e88dc2cc7903ef058a67";do
 path="${spec%:*}";pin="${spec##*:}"
 [[ "$(git -C "$path" rev-parse HEAD)" == "$pin" ]]
 git -C "$path" diff --quiet HEAD --
done
python3 -B "$root/oracle.py" --self-test | tee "$out/oracle-selftest.log"
python3 -B "$repo/gate-gl/provider_trace.py" "$cafe" "$gx" "$work/provider-trace.json"
bash "$repo/gate-gl/build_cafeglsl.sh" "$cafe" "$work" "$repo/gate-gl"
cmake -S "$root" -B "$work" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" \
 -DCMAKE_BUILD_TYPE=Release -DKODI_ROOT="$kodi" -DGX2GL_ROOT="$gx" -DGX2GL_CAFEGLSL_ROOT="$cafe"
cmake --build "$work" --target kodi-uniform-stress.rpx
mapfile -t files < "$work/uniform-stress-files.txt"
[[ "${#files[@]}" == 2 && -f "${files[0]}" && -f "${files[1]}" ]]
cp "${files[1]}" "$out/kodi-uniform-stress.rpx"
cp "$work/kodi-uniform-stress.map" "$out/"
powerpc-eabi-readelf -h "${files[0]}" | tee "$out/elf-format.txt"
powerpc-eabi-nm -C "${files[0]}" > "$out/elf-symbols.txt"
grep -q 'big endian' "$out/elf-format.txt"
grep -q 'PowerPC' "$out/elf-format.txt"
grep -q 'ELF32' "$out/elf-format.txt"
for symbol in glUniformMatrix4fv glGetUniformfv glReadPixels GX2GL_Present;do
 grep -Eq "[[:space:]][Tt][[:space:]]${symbol}$" "$out/elf-symbols.txt"
done
cp "$work/provider-trace.json" "$out/"
cp "$work/video-generated/source-proof.txt" "$out/video-source-proof.txt"
sha256sum "$root/source/main.cpp" "$root/native_gate.cmake" "$root/CMakeLists.txt" "$root/oracle.py" | sed "s|$root/||" > "$out/gate-source-proof.txt"
printf '%s\n' "$head" > "$out/source-commit.txt"
(cd "$out" && sha256sum kodi-uniform-stress.rpx kodi-uniform-stress.map elf-symbols.txt elf-format.txt provider-trace.json video-source-proof.txt gate-source-proof.txt source-commit.txt oracle-selftest.log > SHA256SUMS)
