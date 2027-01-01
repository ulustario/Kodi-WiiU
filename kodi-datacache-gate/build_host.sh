#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
python3 -B "$root/stage_datacache.py" "$src" "$work/staged" "$out/datacache-source-proof.txt"
python3 -B "$repo/kodi-critical-gate/stage_critical.py" "$src" "$work/staged" "$out/critical-source-proof.txt"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
cp "$work/staged/clog-source-proof.txt" "$out/"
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
[[ "$(git -c safe.directory="$repo" -C "$repo" hash-object kodi-xbt-unpack-gate/tests/host_sink.cpp)" == 77dfdfb724068240f004aae48ec714422fb82626 ]]
flags=(-std=c++17 -O2 -Wall -Wextra -Werror -Wno-unused-parameter -DTARGET_POSIX -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS -pthread -ffunction-sections -fdata-sections -I"$work/staged" -I"$src/xbmc" -I"$src/xbmc/settings/lib" -I"$src/xbmc/utils" -isystem "$tmp/fmt/include" -isystem "$tmp/spdlog/include")
g++ "${flags[@]}" -c "$work/staged/cores/DataCacheCore.cpp" -o "$work/datacache.o"
nm -C "$work/datacache.o" > "$out/original-object-symbols.txt"
grep -F 'U CServiceBroker::GetDataCacheCore()' "$out/original-object-symbols.txt" >/dev/null
g++ "${flags[@]}" "$work/datacache.o" "$work/staged/platform/posix/threads/RecursiveMutex.cpp" "$root/source/main.cpp" "$work/staged/kodi_clog_original.cpp" "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" -Wl,--gc-sections,-Map,"$out/host.map" -o "$work/datacache-host"
nm -C "$work/datacache-host" > "$out/linked-symbols.txt"
if grep -E 'CDataCacheCore::GetInstance|CServiceBroker::GetDataCacheCore' "$out/linked-symbols.txt";then echo 'Singleton non supportato collegato';exit 1;fi
for sym in 'CDataCacheCore::CDataCacheCore()' 'CDataCacheCore::~CDataCacheCore()' 'CDataCacheCore::Reset()' 'CDataCacheCore::GetPlayTimes(' 'CDataCacheCore::GetPlayPercentage()' 'CDataCacheCore::GetEditList() const' 'CDataCacheCore::SeekFinished(' 'XbmcThreads::CRecursiveMutex::getRecursiveAttr()' 'CServiceBroker::CServiceBroker()' 'CServiceBroker::~CServiceBroker()';do grep -F "$sym" "$out/linked-symbols.txt" >/dev/null;done
python3 -B - "$out/host.map" <<'PY'
import re,sys
s=open(sys.argv[1]).read().split("Memory Configuration",1)[0]
assert re.search(r'\.text\._ZN14CDataCacheCore11GetInstanceEv\s+0x0+\s+0x[0-9a-f]+[^\n]*datacache\.o',s), "GetInstance discarded section missing"
PY
timeout 20 "$work/datacache-host" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
cp "$src/LICENSE.md" "$out/LICENSE.Kodi.md"
cp "$src/LICENSES/GPL-2.0-or-later" "$out/LICENSE.GPL-2.0-or-later"
