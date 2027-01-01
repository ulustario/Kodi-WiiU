#!/usr/bin/env bash
set -euo pipefail
src="$(realpath "$1")"
prior="$(realpath "$2")"
mkdir -p "$3";out="$(realpath "$3")"
here="$(cd "$(dirname "$0")" && pwd)";repo="$(cd "$here/.." && pwd)"
# Reuse only the pinned prior local gate dependency source extraction, not its binary.
test "$(git hash-object "$repo/kodi-local-posix-gate/stage_local.py")" = 5adbcae2c4468378f0ec16e7fd19b3cf2710bcd4
test "$(git hash-object "$repo/kodi-local-posix-gate/host/host_sink.cpp")" = 215b32683a77829d834c281532cb39bf462c0169
test "$(git hash-object "$repo/kodi-clog-gate/stage_clog.py")" = ee0c376defd8b6b61d65d48b0405b5a6ca82cb27
test ! -e "$out/staged"
python3 "$repo/kodi-local-posix-gate/stage_local.py" "$src" "$out/staged"
python3 "$repo/kodi-clog-gate/stage_clog.py" "$src" "$out/staged"
python3 "$here/stage_special.py" "$src" "$out/staged" > "$out/special-source-proof.txt"
deps="$prior/deps"
s="$src/xbmc"
g++ -std=c++17 -O1 -ffunction-sections -fdata-sections -DTARGET_POSIX -DTARGET_WIIU -DKODI_WIIU_LOCAL_VFS_TEST -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL \
 -I"$out/staged" -I"$s" -I"$s/platform/posix" -I"$s/platform/posix/filesystem" -I"$s/filesystem" -I"$s/utils" \
 -I"$deps/fmt-9.1.0/include" -I"$deps/spdlog-1.10.0/include" -I"$deps/pcre-host" -I"$deps/libcdio-0.80/include" \
 "$out/staged/"{special-original-local,URL-local,StringUtils-local,UrlOptions-lifetime,Variant,kodi_clog_original}.cpp \
 "$repo/kodi-local-posix-gate/host/host_sink.cpp" "$here/test.cpp" -pthread -Wl,--gc-sections -o "$out/special-host"
nm -C "$out/special-host" > "$out/symbols.txt"
for sym in 'CSpecialProtocol::TranslatePath(' 'CSpecialProtocol::SetMasterProfilePath(' 'CURL::Parse(' 'URIUtils::AddFileToFolder(' 'CUtil::ValidatePath(';do
 grep -F "$sym" "$out/symbols.txt" >/dev/null
done
if grep -E 'CServiceBroker::(GetNetwork|GetVFSAddonCache|GetSettingsComponent)|CWakeOnAccess::|CPasswordManager::' "$out/symbols.txt";then exit 1;fi
"$out/special-host" | tee "$out/result.log"
grep -Fx 'KODI_SPECIAL_PROFILE_PATH_HOST_PASS checks=20 original_local_branch=1 files=0' "$out/result.log"
