#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(realpath "$1")"
work="$(realpath -m "$2")"
out="$(realpath -m "$3")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "$head" =~ ^[0-9a-f]{40}$ ]]
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$head" == "${GITHUB_SHA:?}" && "$(realpath "${GITHUB_WORKSPACE:?}")" == "$repo" ]]
fi
mkdir -p "$work" "$out"
python3 -B "$root/stage_critical.py" "$src" "$work/stage" "$out/source-proof.txt"
# Su host si usa ancora l'originale CRecursiveMutex POSIX, non si simula OSMutex.
g++ -std=c++17 -O2 -Wall -Wextra -Werror -DTARGET_POSIX -pthread \
 -I"$work/stage" -I"$root/source" "$work/stage/platform/posix/threads/RecursiveMutex.cpp" \
 "$root/source/critical_probe.cpp" "$root/tests/host_main.cpp" -o "$work/critical-host"
timeout 20 "$work/critical-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
tool="$DEVKITPPC/bin/powerpc-eabi-"
printf '%s\n' '#include "threads/CriticalSection.h"' | \
 "${tool}g++" -mcpu=750 -meabi -mhard-float -D__WIIU__ -DTARGET_POSIX -I"$DEVKITPRO/wut/include" \
 -I"$work/stage" -I"$root/source" -E -x c++ - > "$work/preprocessor.txt"
grep -F 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CWiiURecursiveMutex>' "$work/preprocessor.txt" > "$out/target-preprocessor.txt"
if grep -Fq 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CRecursiveMutex>' "$work/preprocessor.txt"; then
    echo "Backend POSIX selezionato per errore" >&2;exit 1
fi
cmake -S "$root" -B "$work/native" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DCMAKE_BUILD_TYPE=Release -DKODI_STAGE="$work/stage"
cmake --build "$work/native" --parallel "$(nproc)"
mapfile -t output_files < "$work/native/gate-files.txt"
[[ "${#output_files[@]}" == 2 && -f "${output_files[0]}" && -f "${output_files[1]}" ]]
cp "${output_files[1]}" "$out/kodi-wiiu-critical-gate.rpx"
"${tool}nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in OSInitMutex OSLockMutex OSTryLockMutex OSUnlockMutex OSCreateThread OSJoinThread 'kodi_critical::Run'; do
 grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
# Record actual toolchain/header, not an assumed SDK version.
dkp-pacman -Q devkitPPC wut wut-tools wiiu-cmake devkitppc-newlib > "$out/toolchain.txt"
sha256sum "$DEVKITPRO/wut/include/coreinit/mutex.h" "$root/source/wiiu_recursive_mutex.h" > "$out/wut-provider.sha256"
printf '%s\n' "$head" > "$out/source-commit.txt"
printf '%s\n' "https://github.com/xbmc/xbmc/tree/a3a448d26b8d560a65655dab2cd122994dc4e146" "https://github.com/ulustario/Kodi-WiiU/tree/$head" > "$out/source-pins.txt"
cp "$src/LICENSE.md" "$out/LICENSE.Kodi.md"
cp "$src/LICENSES/GPL-2.0-or-later" "$out/LICENSE.GPL-2.0-or-later"
(cd "$out" && sha256sum kodi-wiiu-critical-gate.rpx > SHA256SUMS)
echo 'KODI_CRITICAL_NATIVE_BUILD_PASS (guest non ancora verificato)'
