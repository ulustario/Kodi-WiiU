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
mkdir -p "$work/gate" "$out/content/system/shaders/GL/1.5" "$out/settings" "$out/playback" "$out/gl" "$out/sd"
profile="OFF"
[[ "$profile" == OFF || "$profile" == ON ]]
printf '%s\n' "$profile" > "$out/sd/storage-profile.txt"
g++ -std=c++17 -Wall -Wextra -Werror -I"$root/source" "$root/tests/policy.cpp" -o "$work/policy-host"
"$work/policy-host" | tee "$out/sd/policy-host.log"
python3 "$repo/gate-gl/provider_trace.py" "$cafe" "$gx" "$work/gate/provider-trace.json"
bash "$repo/gate-gl/build_cafeglsl.sh" "$cafe" "$work/gate" "$repo/gate-gl"
bash "$repo/gate-gl/local-bundle/prepare.sh" "$kodi" "$work/gate/local-bundle-work"
# Solo sorgenti GLSL originali e grafica sintetica. Il clip SD resta esterno al WUHB.
cp "$kodi/system/shaders/GL/1.5/"*.glsl "$out/content/system/shaders/GL/1.5/"
cp -r "$work/gate/local-bundle-work/content/xbt-fixtures" "$out/content/"
(cd "$out/content/xbt-fixtures" && sha256sum -c "$work/gate/local-bundle-work/proof/fixtures.sha256")
mkdir -p "$work/settings-stage" "$work/playback-stage"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$kodi" "$work/settings-stage"
python3 -B "$repo/kodi-settings-gate/stage_settings.py" "$kodi" "$work/settings-stage"
python3 -B "$repo/kodi-settings-controls-gate/stage_controls.py" "$kodi" "$work/settings-stage"
python3 -B "$repo/kodi-settings-base-gate/stage_base.py" "$kodi" "$work/settings-stage"
GITHUB_OUTPUT="$work/settings-xml-output.txt" bash "$repo/kodi-settings-gate/build_xml_prefix.sh" wiiu "$kodi" "$work/xml-work" "$repo/build/kodi-settings-xml-prefix" "$out/settings"
cp "$work/settings-stage/"*-source-proof.txt "$out/settings/"
python3 -B "$repo/kodi-buffer-gate/stage_original.py" "$kodi" "$work/playback-stage"
python3 -B "$repo/kodi-picture-gate/stage_picture.py" "$kodi" "$work/playback-stage"
python3 -B "$repo/kodi-critical-gate/stage_critical.py" "$kodi" "$work/playback-stage/locks" "$out/playback/critical-source-proof.txt"
python3 -B "$repo/kodi-local-playback-gate/stage_local_playback.py" "$kodi" "$work/playback-stage" "$out/playback/local-playback-source-proof.txt"
cp "$work/playback-stage/"*source-proof.txt "$out/playback/"
# Verifica esattamente il già collaudato prefisso MP4: cache hit non ricompila librerie.
GITHUB_OUTPUT="$work/ffmpeg-output.txt" bash "$repo/ffcodec-mp4-gate/build.sh" "$repo/build/ffcodec-mp4-work" "$repo/build/ffcodec-mp4-prefix" "$out/playback/baseline"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DKODI_ROOT="$kodi" -DGX2GL_ROOT="$gx" -DGX2GL_CAFEGLSL_ROOT="$cafe" \
 -DSETTINGS_STAGE="$work/settings-stage" -DPLAYBACK_STAGE="$work/playback-stage" -DAPP_CONTENT="$out/content" -DKODI_SD_APP_PADDED="$profile"
# Prova di selezione effettiva, stesso ordinamento dello stage settings.
printf '%s\n' '#include "threads/CriticalSection.h"' | \
 "$DEVKITPPC/bin/powerpc-eabi-g++" -std=c++17 -mcpu=750 -meabi -mhard-float -D__WIIU__ -DTARGET_POSIX \
 -I"$work/settings-stage" -I"$kodi/xbmc" -I"$DEVKITPRO/wut/include" -E -x c++ - > "$work/settings-preprocessed.txt"
grep -F 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CWiiURecursiveMutex>' "$work/settings-preprocessed.txt" > "$out/settings/native-lock-preprocessor.txt"
if grep -Fq 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CRecursiveMutex>' "$work/settings-preprocessed.txt";then exit 1;fi
cmake --build "$work/gate" --parallel 2 --target kodi-wiiu-sd-browser-selftest_wuhb
# Gli stessi header OSMutex originali/adattati, senza doppio ABI.
cmp "$work/playback-stage/locks/threads/CriticalSection.h" "$work/gate/graphic-context-source/threads/CriticalSection.h"
cmp "$work/playback-stage/locks/threads/Lockables.h" "$work/gate/graphic-context-source/threads/Lockables.h"
cmp "$repo/kodi-critical-gate/source/wiiu_recursive_mutex.h" "$work/gate/graphic-context-source/wiiu_recursive_mutex.h"
cmp "$work/settings-stage/kodi_clog_original.h" "$work/gate/texture-source/kodi_clog_original.h"
for header in threads/CriticalSection.h threads/Lockables.h wiiu_recursive_mutex.h;do
 cmp "$work/settings-stage/$header" "$work/gate/graphic-context-source/$header"
done
cp "$work/settings-stage/app-settings-shared-proof.txt" "$out/settings/"
cp "$work/gate/provider-trace.json" "$work/gate/"original-*.sha256 "$work/gate/"staged-*.sha256 "$out/gl/"
cp -r "$work/gate/video-generated" "$out/gl/"
for mode in sd-browser;do
 mapfile -t output_files < "$work/gate/$mode-files.txt"
 [[ "${#output_files[@]}" -eq 3 ]]
 python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/$mode-format.txt"
 cp "${output_files[1]}" "$out/kodi-wiiu-sd-browser-selftest.rpx"
 cp "${output_files[2]}" "$out/kodi-wiiu-sd-browser-selftest.wuhb"
 cp "$work/gate/kodi-wiiu-sd-browser-selftest.map" "$out/"
 "$DEVKITPPC/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/$mode-symbols.txt"
 for symbol in 'CSettingsBase::Initialize()' 'CSettingsBase::Uninitialize()' 'CGUIImage::Render()' 'CGUIControl::SendMouseEvent(' \
  'CTouchTranslator::TranslateTouchAction(' 'CGUIAction::ExecuteActions(' 'kodi_local_file_playback::PlayMountedSdFile(' 'kodi_video_present::VideoPresenter::Present(' \
  'CDVDVideoCodecFFmpeg::GetPictureCommon(' 'CConvertMatrix::GetYuvMat()' 'avcodec_receive_frame' 'GX2GL_Present' 'VPADRead' 'OSInitMutex' \
  'WHBMountSdCard' 'WHBGetSdCardMountPath' 'WHBUnmountSdCard' 'FSGetMountSource' 'FSMount' 'FSUnmount' 'FSAddClient' 'FSOpenDir' 'FSReadDir' 'FSCloseDir' 'FSDelClient' \
  'avio_alloc_context' 'avformat_open_input' 'fopen' 'fread' 'fseek' 'fstat' 'fclose';do
  grep -F "$symbol" "$out/$mode-symbols.txt" >/dev/null
 done
 # Non collegare servizi fittizi o percorsi non ancora supportati.
 if grep -E 'CreateUUID|kodi_local_playback::PlayFixture\(|KodiDecodeToPicture' "$out/$mode-symbols.txt";then exit 1;fi
 for symbol in 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()';do
  [[ "$(grep -Fc " T $symbol" "$out/$mode-symbols.txt")" == 1 ]]
 done
done
printf '%s\n' "$head" > "$out/source-commit.txt"
# Fixture esterna esatta e separata: nessun MP4 nel content del WUHB.
if find "$out/content" -type f -iname '*.mp4' | grep -q .;then exit 1;fi
python3 -B "$repo/kodi-local-file-playback-gate/generate_fixtures.py" "$repo/ffcodec-mp4-gate/source/fixture_mp4.h" "$out/sd-fixtures"
(cd "$out/sd-fixtures" && sha256sum sample.mp4 tiny.mp4 malformed.mp4 oversize.mp4 > "$out/sd/fixtures.sha256")
printf '%s  %s\n' 65f33a68912e99f63ef5c62777b7d28a570704ebb5b9284b18651471efa92b99 "$DEVKITPRO/wut/include/whb/sdcard.h" | sha256sum -c > "$out/sd/wut-sd-header-proof.txt"
dkp-pacman -Q wut > "$out/sd/wut-version.txt"
(cd "$repo" && sha256sum kodi-local-file-playback-gate/source/local_file_playback.cpp kodi-local-file-playback-gate/source/local_file_playback.h kodi-local-file-playback-gate/source/packet_bounds.h kodi-local-file-playback-gate/tests/packet_bounds_vectors.h > "$out/sd/decoder-source-proof.txt")
(cd "$repo" && sha256sum kodi-local-app-gate/CMakeLists.txt kodi-local-app-gate/source/main.cpp kodi-local-app-gate/source/display.cpp kodi-local-app-gate/source/display.hpp > "$out/sd/embedded-source-proof.txt")
cp "$kodi/LICENSE.md" "$out/Kodi-LICENSE.md";cp "$kodi/LICENSES/GPL-2.0-or-later" "$out/Kodi-GPL-2.0-or-later"
cp "$gx/LICENSE" "$out/GX2GL-LICENSE";cp "$work/gate/local-bundle-work/proof/fixtures.sha256" "$out/gl/"
(cd "$out" && sha256sum *.rpx *.wuhb > SHA256SUMS && find content -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > content.sha256)
printf '%s  %s\n' c053b5deeedea89df7be217bda1f24ecfb87df02e97531b88c1ac5138bda0617 "$DEVKITPRO/wut/include/coreinit/filesystem.h" | sha256sum -c > "$out/sd/wut-filesystem-header-proof.txt"
(cd "$repo" && sha256sum kodi-local-app-sd-gate/source/main.cpp kodi-local-app-sd-gate/CMakeLists.txt gate-gl/gui-image-local/screen.cpp gate-gl/gui-image-local/screen.hpp > "$out/sd/browser-reuse-proof.txt")
(cd "$root" && sha256sum source/main.cpp source/directory_policy.h source/directory_scan.h tests/policy.cpp > "$out/sd/browser-source-proof.txt")
python3 -B "$root/tests/oracle.py" --self-test
echo "KODI_SD_BROWSER_BUILD_PASS (native execution not tested)"
