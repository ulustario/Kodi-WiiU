#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
python3 -B "$root/stage_videosettings.py" "$src" "$work/staged" "$out/videosettings-source-proof.txt"
python3 -B "$repo/kodi-critical-gate/stage_critical.py" "$src" "$work/staged" "$out/critical-source-proof.txt"
tmp="$(mktemp -d "$work/fmt.XXXXXX")"
mkdir "$tmp/fmt"
fmt_sha=a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be
grep -Fx "SHA512=$fmt_sha" "$src/tools/depends/target/fmt/FMT-VERSION" >/dev/null
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/fmt-9.1.0.tar.gz -o "$tmp/fmt.tar.gz"
printf '%s  %s\n' "$fmt_sha" "$tmp/fmt.tar.gz" | sha512sum -c
tar -xzf "$tmp/fmt.tar.gz" --strip-components=1 -C "$tmp/fmt"
cp "$tmp/fmt/LICENSE.rst" "$out/host-fmt-LICENSE.rst"
cp "$src/tools/depends/target/fmt/FMT-VERSION" "$out/"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -DTARGET_POSIX -DFMT_HEADER_ONLY -pthread -ffunction-sections -fdata-sections -I"$work/staged" -isystem "$tmp/fmt/include" "$work/staged/cores/VideoSettings.cpp" "$work/staged/platform/posix/threads/RecursiveMutex.cpp" "$root/source/main.cpp" -Wl,--gc-sections,-Map,"$out/host.map" -o "$work/videosettings-host"
nm -C "$work/videosettings-host" > "$out/linked-symbols.txt"
for sym in 'CVideoSettings::CVideoSettings()' 'CVideoSettings::operator!=' 'CVideoSettingsLocked::CVideoSettingsLocked(' 'CVideoSettingsLocked::SetViewMode(' 'CVideoSettingsLocked::SetSubtitleVerticalPosition(' 'CVideoSettingsLocked::SetVolumeAmplification(' 'XbmcThreads::CRecursiveMutex::getRecursiveAttr()';do grep -F "$sym" "$out/linked-symbols.txt" >/dev/null;done
if grep -E 'CServiceBroker|CSettingsComponent|GetAdvancedSettings' "$out/linked-symbols.txt";then echo 'Servizio non supportato collegato';exit 1;fi
timeout 20 "$work/videosettings-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
cp "$src/LICENSE.md" "$out/LICENSE.Kodi.md"
cp "$src/LICENSES/GPL-2.0-or-later" "$out/LICENSE.GPL-2.0-or-later"
