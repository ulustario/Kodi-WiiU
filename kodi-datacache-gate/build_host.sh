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
flags=(-std=c++17 -O2 -Wall -Wextra -Werror -DTARGET_POSIX -pthread -ffunction-sections -fdata-sections -I"$work/staged")
g++ "${flags[@]}" -c "$work/staged/cores/DataCacheCore.cpp" -o "$work/datacache.o"
nm -C "$work/datacache.o" > "$out/original-object-symbols.txt"
grep -F 'U CServiceBroker::GetDataCacheCore()' "$out/original-object-symbols.txt" >/dev/null
g++ "${flags[@]}" "$work/datacache.o" "$work/staged/platform/posix/threads/RecursiveMutex.cpp" "$root/source/main.cpp" -Wl,--gc-sections,-Map,"$out/host.map" -o "$work/datacache-host"
nm -C "$work/datacache-host" > "$out/linked-symbols.txt"
if grep -E 'CDataCacheCore::GetInstance|CServiceBroker::GetDataCacheCore' "$out/linked-symbols.txt";then echo 'Singleton non supportato collegato';exit 1;fi
for sym in 'CDataCacheCore::CDataCacheCore()' 'CDataCacheCore::~CDataCacheCore()' 'CDataCacheCore::Reset()' 'CDataCacheCore::GetPlayTimes(' 'CDataCacheCore::GetPlayPercentage()' 'CDataCacheCore::GetEditList() const' 'CDataCacheCore::SeekFinished(' 'XbmcThreads::CRecursiveMutex::getRecursiveAttr()';do grep -F "$sym" "$out/linked-symbols.txt" >/dev/null;done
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
