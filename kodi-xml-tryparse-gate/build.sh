#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
xmlprefix="$repo/build/kodi-settings-xml-prefix"
logprefix="$repo/build/kodi-platform-log-prefix"
pcreprefix="$repo/build/kodi-regex-pcre-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}" "${DEVKITPPC:?DEVKITPPC non definito}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
python3 -B "$repo/kodi-regex-gate/stage_regex.py" "$src" "$work/staged"
python3 -B "$repo/kodi-charset-static-gate/stage_charset.py" "$src" "$work/staged"
python3 -B "$root/stage_tryparse.py" "$src" "$work/staged"
cp "$work/staged/"{clog-source-proof.txt,regex-source-proof.txt,charset-source-proof.txt,xml-tryparse-source-proof.txt} "$out/"
: > "$work/xml-output.txt"; : > "$work/log-output.txt"; : > "$work/pcre-output.txt"
mkdir -p "$out/xml" "$out/log" "$out/pcre"
GITHUB_OUTPUT="$work/pcre-output.txt" bash "$repo/kodi-regex-gate/build_pcre_prefix.sh" "$src" "$work/pcre-work" "$pcreprefix" "$out/pcre"
GITHUB_OUTPUT="$work/xml-output.txt" bash "$repo/kodi-settings-gate/build_xml_prefix.sh" wiiu "$src" "$work/xml-work" "$xmlprefix" "$out/xml"
GITHUB_OUTPUT="$work/log-output.txt" bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/log-work" "$work/log-proof"
cp "$work/log-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/log/"
iconv_prefix="$repo/build/kodi-iconv-prefix";mkdir -p "$out/iconv"
: > "$work/iconv-output.txt"
GITHUB_OUTPUT="$work/iconv-output.txt" bash "$repo/kodi-iconv-gate/build_iconv_prefix.sh" "$src" "$work/iconv-work" "$iconv_prefix" "$out/iconv"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DPCRE_PREFIX="$pcreprefix" -DICONV_PREFIX="$iconv_prefix" -DXML_PREFIX="$xmlprefix" -DLOG_PREFIX="$logprefix" -DKODI_SOURCE="$src" -DKODI_STAGE="$work/staged" \
    -Dfmt_DIR="$logprefix/lib/cmake/fmt" -Dspdlog_DIR="$logprefix/lib/cmake/spdlog" \
    -DCMAKE_PREFIX_PATH="$logprefix" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-xml-tryparse-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-xml-tryparse-gate.wuhb"
cp "$work/gate/kodi-xml-tryparse-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-xml-tryparse-gate.rpx kodi-wiiu-xml-tryparse-gate.wuhb > SHA256SUMS)
printf '%s\n' "$head" > "$out/source-commit.txt"
"${DEVKITPPC}/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'CRegExp::RegComp(' 'CRegExp::PrivateRegFind(' 'CCharsetConverter::ToUtf8(' 'CXBMCTinyXML::TryParse(' \
    'CXBMCTinyXML::InternalParse(' 'pcre_compile' 'pcre_exec' 'pcre_config' libiconv_open libiconv libiconv_close _libiconv_version 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()'; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null || { echo "Simbolo assente: $symbol";exit 1; }
done
# Prova sezione originale quando GetLogging e' incorporato e scartato.
if ! grep -F 'CServiceBroker::GetLogging()' "$out/linked-symbols.txt" >/dev/null; then
    awk '/[.]text[.]_ZN14CServiceBroker10GetLoggingEv$/{getline; if($1=="0x00000000"&&$3~/kodi_clog_original[.]o$/) ok=1} END{exit !ok}' "$out/kodi-xml-tryparse-gate.map"
fi
if grep -E 'CreateUUID|g_charsetConverter|g_langInfo|CCharsetConverter::CCharsetConverter\(' "$out/linked-symbols.txt"; then
    echo "UUID non supportato e' stato collegato";exit 1
fi
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    if grep -Fxq 'cache_eligible=true' "$work/iconv-output.txt"; then printf 'iconv_cache_eligible=true\n' >> "$GITHUB_OUTPUT"; fi
    if grep -Fxq 'cache_eligible=true' "$work/pcre-output.txt"; then printf 'pcre_cache_eligible=true\n' >> "$GITHUB_OUTPUT"; fi
    if grep -Fxq 'cache_eligible=true' "$work/xml-output.txt"; then printf 'xml_cache_eligible=true\n' >> "$GITHUB_OUTPUT"; fi
    if grep -Fxq 'cache_eligible=true' "$work/log-output.txt"; then printf 'log_cache_eligible=true\n' >> "$GITHUB_OUTPUT"; fi
fi
echo "KODI_WIIU_XML_TRYPARSE_NATIVE_BUILD_PASS (native execution not tested)"
