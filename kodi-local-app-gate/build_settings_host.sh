#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
python3 -B "$repo/kodi-settings-gate/stage_settings.py" "$src" "$work/staged" --host
python3 -B "$repo/kodi-settings-controls-gate/stage_controls.py" "$src" "$work/staged"
python3 -B "$repo/kodi-settings-base-gate/stage_base.py" "$src" "$work/staged"
cp "$work/staged/"{clog-source-proof.txt,settings-source-proof.txt,controls-source-proof.txt,settings-base-source-proof.txt} "$out/"
bash "$repo/kodi-settings-gate/build_xml_prefix.sh" host "$src" "$work/xml-work" "$work/xml-work/install" "$out/"
tmp="$(mktemp -d "$work/host-log-sources.XXXXXX")"
mkdir "$tmp/fmt" "$tmp/spdlog"
fmt_sha=a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be
spdlog_sha=e82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/fmt-9.1.0.tar.gz -o "$tmp/fmt.tar.gz"
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/spdlog-1.10.0.tar.gz -o "$tmp/spdlog.tar.gz"
printf '%s  %s\n' "$fmt_sha" "$tmp/fmt.tar.gz" "$spdlog_sha" "$tmp/spdlog.tar.gz" | sha512sum -c
tar -xzf "$tmp/fmt.tar.gz" --strip-components=1 -C "$tmp/fmt"
tar -xzf "$tmp/spdlog.tar.gz" --strip-components=1 -C "$tmp/spdlog"
cp "$tmp/fmt/LICENSE.rst" "$out/host-fmt-LICENSE.rst"
cp "$tmp/spdlog/LICENSE" "$out/host-spdlog-LICENSE"
# Riuso sink host autentico già verificato per XBT.
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-xbt-unpack-gate/tests/host_sink.cpp)" == 77dfdfb724068240f004aae48ec714422fb82626 ]]
xmlprefix="$work/xml-work/install"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -Wno-unused-parameter -pthread -ffunction-sections -fdata-sections \
 -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS -DTARGET_POSIX \
 -I"$work/staged" -I"$src/xbmc" -I"$src/xbmc/settings" -I"$src/xbmc/settings/lib" -I"$src/xbmc/utils" -I"$src/xbmc/platform/posix/threads" \
 -isystem "$tmp/fmt/include" -isystem "$tmp/spdlog/include" -isystem "$xmlprefix/include" \
 "$work/staged/"*.cpp "$root/source/app_settings.cpp" "$root/tests/settings_host.cpp" -I"$root/source" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" \
 "$xmlprefix/lib/libtinyxml.a" "$xmlprefix/lib/libtinyxml2.a" -Wl,--gc-sections,-Map,"$out/settings-base-host.map" -o "$work/settings-base-host"
nm -C "$work/settings-base-host" > "$out/settings-base-host-symbols.txt"
if grep -F 'CreateUUID' "$out/settings-base-host-symbols.txt"; then
    echo "UUID non supportato e' stato collegato";exit 1
fi
grep -F '.text._ZN8CSetting13MakeReference' "$out/settings-base-host.map"
if grep -F 'CXBMCTinyXML::Parse(' "$out/settings-base-host-symbols.txt"; then
    echo "Percorso charset non supportato e' stato collegato";exit 1
fi
grep -F '.text._ZNK13CSettingsBase15SaveValuesToXml' "$out/settings-base-host.map"
"$work/settings-base-host" | tee "$out/host.log"
grep -Fx "KODI_LOCAL_APP_SETTINGS_PASS original=1 loads=2 unloads=2 autoplay=0 writes=0" "$out/host.log"
