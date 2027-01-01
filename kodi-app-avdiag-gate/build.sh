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
mkdir -p "$work/gate" "$out/content/system/shaders/GL/1.5" "$out/settings" "$out/playback" "$out/gl"
python3 "$repo/gate-gl/provider_trace.py" "$cafe" "$gx" "$work/gate/provider-trace.json"
bash "$repo/gate-gl/build_cafeglsl.sh" "$cafe" "$work/gate" "$repo/gate-gl"
bash "$repo/gate-gl/local-bundle/prepare.sh" "$kodi" "$work/gate/local-bundle-work"
# Solo sorgenti GLSL originali, grafica sintetica e clip silenzioso incorporato.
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
 -DSETTINGS_STAGE="$work/settings-stage" -DPLAYBACK_STAGE="$work/playback-stage" -DAPP_CONTENT="$out/content"
# Prova di selezione effettiva, stesso ordinamento dello stage settings.
printf '%s\n' '#include "threads/CriticalSection.h"' | \
 "$DEVKITPPC/bin/powerpc-eabi-g++" -std=c++17 -mcpu=750 -meabi -mhard-float -D__WIIU__ -DTARGET_POSIX \
 -I"$work/settings-stage" -I"$kodi/xbmc" -I"$DEVKITPRO/wut/include" -E -x c++ - > "$work/settings-preprocessed.txt"
grep -F 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CWiiURecursiveMutex>' "$work/settings-preprocessed.txt" > "$out/settings/native-lock-preprocessor.txt"
if grep -Fq 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CRecursiveMutex>' "$work/settings-preprocessed.txt";then exit 1;fi
sha256sum "$repo/kodi-local-app-gate/source/display.hpp" "$repo/kodi-local-app-gate/source/display.cpp" "$root/stage_display.py" "$work/gate/avdiag-display/av_display.hpp" "$work/gate/avdiag-display/av_display.cpp" "$root/source/main.cpp" "$root/verify_guest.py" > "$out/avdiag-display-source-proof.txt"
cmake --build "$work/gate" --parallel 2 --target kodi-wiiu-app-avdiag_wuhb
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
for mode in avdiag;do
 mapfile -t output_files < "$work/gate/$mode-files.txt"
 [[ "${#output_files[@]}" -eq 3 ]]
 python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/$mode-format.txt"
 cp "${output_files[1]}" "$out/kodi-wiiu-app-$mode.rpx"
 cp "${output_files[2]}" "$out/kodi-wiiu-app-$mode.wuhb"
 cp "$work/gate/kodi-wiiu-app-$mode.map" "$out/"
 "$DEVKITPPC/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/$mode-symbols.txt"
 for symbol in 'CSettingsBase::Initialize()' 'CSettingsBase::Uninitialize()' 'CGUIImage::Render()' 'CGUIControl::SendMouseEvent(' \
  'CTouchTranslator::TranslateTouchAction(' 'CGUIAction::ExecuteActions(' 'kodi_local_playback::PlayFixture(' 'kodi_video_present::VideoPresenter::Present(' \
  'CDVDVideoCodecFFmpeg::GetPictureCommon(' 'CConvertMatrix::GetYuvMat()' 'avcodec_receive_frame' 'GX2GL_Present' 'VPADRead' 'OSInitMutex' 'AXAcquireVoice' 'AXGetVoiceOffsets' 'AXQuit' 'kodiwiiu::audio_start(' 'kodiwiiu::audio_poll()' 'kodi_local_app::Display::PresentTexture(';do
  grep -F "$symbol" "$out/$mode-symbols.txt" >/dev/null
 done
 # Non collegare servizi fittizi o percorsi non ancora supportati.
 if grep -F 'CreateUUID' "$out/$mode-symbols.txt";then exit 1;fi
 for symbol in 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()';do
  [[ "$(grep -Fc " T $symbol" "$out/$mode-symbols.txt")" == 1 ]]
 done
done
printf '%s\n' "$head" > "$out/source-commit.txt"
cp "$kodi/LICENSE.md" "$out/Kodi-LICENSE.md";cp "$kodi/LICENSES/GPL-2.0-or-later" "$out/Kodi-GPL-2.0-or-later"
cp "$gx/LICENSE" "$out/GX2GL-LICENSE";cp "$work/gate/local-bundle-work/proof/fixtures.sha256" "$out/gl/"
(cd "$out" && sha256sum *.rpx *.wuhb > SHA256SUMS && find content -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > content.sha256)
python3 -B "$root/verify_guest.py" --selftest
echo "KODI_AVDIAG_BUILD_PASS (native execution not tested)"
