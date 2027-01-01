#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
prefix="$repo/build/kodi-platform-log-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
python3 -B "$repo/kodi-charset-static-gate/stage_charset.py" "$src" "$work/staged"
python3 -B "$root/stage_detect.py" "$src" "$work/staged"
cp "$work/staged/"{clog-source-proof.txt,charset-source-proof.txt,charset-detect-source-proof.txt} "$out/"
# Riuso identico del prefix già installato e verificato; nessun'altra cache.
bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/prior-work" "$work/prior-proof"
cp "$work/prior-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/"
iconv_prefix="$repo/build/kodi-iconv-prefix";mkdir -p "$out/iconv"
: > "$work/iconv-output.txt"
GITHUB_OUTPUT="$work/iconv-output.txt" bash "$repo/kodi-iconv-gate/build_iconv_prefix.sh" "$src" "$work/iconv-work" "$iconv_prefix" "$out/iconv"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DLOG_PREFIX="$prefix" -DICONV_PREFIX="$iconv_prefix" -DKODI_SOURCE="$src" -DKODI_STAGE="$work/staged" \
    -Dfmt_DIR="$prefix/lib/cmake/fmt" -Dspdlog_DIR="$prefix/lib/cmake/spdlog" \
    -DCMAKE_PREFIX_PATH="$prefix" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-charset-detect-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-charset-detect-gate.wuhb"
cp "$work/gate/kodi-charset-detect-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-charset-detect-gate.rpx kodi-wiiu-charset-detect-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()' \
    'IPlatformLog::CreatePlatformLog()' 'CCharsetConverter::ToUtf8(' 'CCharsetConverter::utf8To(' 'CCharsetDetection::GetBomEncoding' 'CCharsetDetection::DetectXmlEncoding(' 'CCharsetDetection::GetXmlEncodingFromDeclaration(' libiconv_open libiconv libiconv_close _libiconv_version; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
# Il compilatore puo incorporare GetLogging nei corpi CLog; prova la sezione
# originale scartata dal linker quando manca il simbolo out-of-line.
if ! grep -F 'CServiceBroker::GetLogging()' "$out/linked-symbols.txt" >/dev/null; then
    awk '/[.]text[.]_ZN14CServiceBroker10GetLoggingEv$/{getline; if($1=="0x00000000"&&$3~/kodi_clog_original[.]o$/) ok=1} END{exit !ok}' "$out/kodi-charset-detect-gate.map"
fi
if grep -E 'CreateUUID|g_charsetConverter|CCharsetConverter::CCharsetConverter\(' "$out/linked-symbols.txt"; then
    echo "Servizio globale non supportato e' stato collegato";exit 1
fi
if [[ -n "${GITHUB_OUTPUT:-}" ]] && grep -Fxq 'cache_eligible=true' "$work/iconv-output.txt";then printf 'iconv_cache_eligible=true\n' >> "$GITHUB_OUTPUT";fi
echo "KODI_WIIU_CHARSET_DETECT_NATIVE_BUILD_PASS (native execution not tested)"
