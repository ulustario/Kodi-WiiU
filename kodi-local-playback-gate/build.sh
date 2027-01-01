#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
if [[ $# != 3 ]]; then
    echo "Uso: bash kodi-local-playback-gate/build.sh <Kodi-pinned> <work-dir> <artifact-dir>" >&2
    exit 2
fi
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
prefix="$repo/build/ffcodec-mp4-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
python3 -B "$repo/kodi-buffer-gate/stage_original.py" "$src" "$work/staged"
python3 -B "$repo/kodi-picture-gate/stage_picture.py" "$src" "$work/staged"
cp "$work/staged/"{source-proof.txt,picture-source-proof.txt} "$out/"
python3 -B "$repo/kodi-critical-gate/stage_critical.py" "$src" "$work/staged/locks" "$out/critical-source-proof.txt"
python3 -B "$root/stage_local_playback.py" "$src" "$work/staged" "$out/local-playback-source-proof.txt"
cp "$work/staged/LICENSE.LGPL-2.1-or-later" "$out/"
printf '%s\n' '#include "threads/CriticalSection.h"' | "$DEVKITPPC/bin/powerpc-eabi-g++" -mcpu=750 -meabi -mhard-float -D__WIIU__ -DTARGET_POSIX -I"$DEVKITPRO/wut/include" -I"$work/staged/locks" -I"$repo/kodi-critical-gate/source" -E -x c++ - > "$work/preprocessor.txt"
grep -F 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CWiiURecursiveMutex>' "$work/preprocessor.txt" > "$out/target-preprocessor.txt"
if grep -Fq 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CRecursiveMutex>' "$work/preprocessor.txt"; then exit 1;fi
cp "$src/LICENSE.md" "$out/Kodi-LICENSE.md"
cp "$src/LICENSES/GPL-2.0-or-later" "$out/Kodi-GPL-2.0-or-later"
# Stessa cache MP4, verifica integrale con script esistente e librerie reali.
# Cache hit: non ricompila librerie; ricrea solo il piccolo RPX baseline.
mkdir -p "$work/baseline-proof"
bash "$repo/ffcodec-mp4-gate/build.sh" "$repo/build/ffcodec-mp4-work" "$prefix" "$work/baseline-proof"
cp "$work/baseline-proof/"{ffmpeg-identity.txt,installed.sha256,config.h,config_components.h,COPYING.LGPLv2.1,target-archive-headers.txt} "$out/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DFFMPEG_PREFIX="$prefix" -DKODI_SOURCE="$src" -DKODI_STAGE="$work/staged" \
    -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-local-playback-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-local-playback-gate.wuhb"
cp "$work/gate/kodi-local-playback-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-local-playback-gate.rpx kodi-wiiu-local-playback-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'VideoPicture::CopyRef(' 'VideoPicture::Reset()' 'CDVDVideoCodecFFmpeg::GetPictureCommon(' av_frame_move_ref 'CVideoBufferPoolFFmpeg::Get()' 'CConvertMatrix::GetYuvMat()' 'kodi_local_playback::PlayFixture(' KodiDecodeToPicture avcodec_send_packet avcodec_receive_frame OSInitMutex OSLockMutex OSUnlockMutex; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
python3 -B "$root/tests/oracle.py" --self-test
echo "KODI_WIIU_LOCAL_PLAYBACK_BUILD_PASS (native execution not tested)"
