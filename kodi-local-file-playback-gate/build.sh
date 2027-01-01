#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
if [[ $# != 3 ]]; then
    echo "Uso: bash kodi-local-file-playback-gate/build.sh <Kodi-pinned> <work-dir> <artifact-dir>" >&2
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
python3 -B "$repo/kodi-local-playback-gate/stage_local_playback.py" "$src" "$work/staged" "$out/local-file-source-proof.txt"
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-local-playback-gate/source/local_playback.h)" == 4a7a88822dc80fa529f2cfb696c7d7caff2698fa ]]
python3 -B "$root/generate_fixtures.py" "$repo/ffcodec-mp4-gate/source/fixture_mp4.h" "$out/sd-fixtures"
(cd "$out/sd-fixtures" && sha256sum sample.mp4 tiny.mp4 malformed.mp4 oversize.mp4 > "$out/sd-fixtures.sha256")
printf "%s  %s\n" 65f33a68912e99f63ef5c62777b7d28a570704ebb5b9284b18651471efa92b99 "$DEVKITPRO/wut/include/whb/sdcard.h" | sha256sum -c > "$out/wut-sd-header-proof.txt"
dkp-pacman -Q wut > "$out/wut-version.txt"
printf "%s\n" "WUT v1.9.2 libraries/libwhb/include/whb/sdcard.h blob bee1a8c48cc4c395e514e534d17912f8a1413800" "WUT v1.9.2 libraries/libwhb/src/sdcard.c blob 3d44cec51d0ac0c42e155c7b667a07741748375c SHA256 310939614e90367053212f85f3b50b6d456ba9c8d4b93334bb866758846ecddb" > "$out/wut-sd-source-proof.txt"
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
cp "${output_files[1]}" "$out/kodi-wiiu-local-file-playback-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-local-file-playback-gate.wuhb"
cp "$work/gate/kodi-local-file-playback-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-local-file-playback-gate.rpx kodi-wiiu-local-file-playback-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'VideoPicture::CopyRef(' 'VideoPicture::Reset()' 'CDVDVideoCodecFFmpeg::GetPictureCommon(' av_frame_move_ref 'CVideoBufferPoolFFmpeg::Get()' 'CConvertMatrix::GetYuvMat()' 'kodi_local_file_playback::PlayMountedSdFile(' avformat_open_input avio_alloc_context avcodec_send_packet avcodec_receive_frame OSInitMutex OSLockMutex OSUnlockMutex WHBMountSdCard WHBGetSdCardMountPath WHBUnmountSdCard FSGetMountSource FSMount FSUnmount fopen fread fseek fstat fclose; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
(cd "$root" && sha256sum source/packet_bounds.h tests/packet_bounds_vectors.h > "$out/packet-bounds-source-proof.txt")
mapfile -t packet_symbols < <("$DEVKITPPC/bin/powerpc-eabi-nm" "${output_files[0]}" | awk '$NF ~ /^_ZN24kodi_local_file_playback12_GLOBAL__N_1L9play_path/ {print $NF}')
[[ "${#packet_symbols[@]}" -eq 1 ]]
"$DEVKITPPC/bin/powerpc-eabi-objdump" -d --disassemble="${packet_symbols[0]}" "${output_files[0]}" > "$out/packet-input-disassembly.txt"
grep -F "<${packet_symbols[0]}>:" "$out/packet-input-disassembly.txt"
python3 -B "$root/tests/oracle.py" --self-test
echo "KODI_WIIU_LOCAL_FILE_BUILD_PASS (native execution not tested)"
