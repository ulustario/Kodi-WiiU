#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
[[ $# == 3 || $# == 4 ]]
src="$(realpath "$1")";archives="$(realpath "$2")";mkdir -p "$3";out="$(realpath "$3")"
repo="$(realpath "${4:-$root/..}")"
[[ ! -e "$out/deps" && ! -e "$out/staged" ]]
# Rerun prior genuine factory, PosixFile and CFile read host proof.
bash "$repo/kodi-local-cfile-gate/host/build.sh" "$src" "$archives" "$out" "$repo"
python3 -B "$root/stage_write.py" "$src" "$out/staged"
deps="$out/deps"
flags=(-std=c++17 -O1 -ffunction-sections -fdata-sections -DTARGET_POSIX -DTARGET_WIIU -DKODI_WIIU_LOCAL_VFS_TEST -DKODI_WIIU_LOCAL_CFILE_TEST -DKODI_WIIU_LOCAL_CFILE_WRITE_TEST -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL
 -I"$out/staged" -I"$src/xbmc" -I"$src/xbmc/platform/posix" -I"$src/xbmc/platform/posix/filesystem" -I"$src/xbmc/filesystem" -I"$src/xbmc/utils"
 -I"$deps/fmt-9.1.0/include" -I"$deps/spdlog-1.10.0/include" -I"$deps/pcre-host" -I"$deps/libcdio-0.80/include")
c++ "${flags[@]}" "$out/staged/"*.cpp "$repo/kodi-local-posix-gate/host/host_sink.cpp" "$root/host/test.cpp" -pthread -Wl,--gc-sections -o "$out/cfile-write-host-test" > "$out/cfile-write-host-build.log" 2>&1
nm -C "$out/cfile-write-host-test" > "$out/cfile-write-symbols.txt"
for sym in 'CFile::OpenForWrite(CURL const&' 'CFile::OpenForWrite(std::' 'CFile::Exists(CURL const&' 'CFile::Exists(std::' 'CFile::Delete(CURL const&' 'CFile::Delete(std::' 'CFile::Rename(CURL const&' 'CFile::Rename(std::' 'CFile::Write(' 'CFile::Open(CURL const&' 'CFile::LoadFile(CURL const&' 'CFile::Read(' 'CFile::Seek(' 'CFile::Close()' 'CFileFactory::CreateLoader(CURL const&)' 'CPosixFile::Open(CURL const&)' 'BitstreamStats::AddSampleBytes(' 'CurrentHostCounter()' 'typeinfo for XbmcCommons::Exception' 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()';do grep -F "$sym" "$out/cfile-write-symbols.txt" >/dev/null;done
! grep -E 'CServiceBroker::(GetNetwork|GetVFSAddonCache|GetSettingsComponent|GetAppComponents)|CWakeOnAccess::|CPasswordManager::|g_directoryCache|URIUtils::SubstitutePath|CFileCache::|CFile::Copy|CURL::Parse\(' "$out/cfile-write-symbols.txt"
"$out/cfile-write-host-test" 2>&1 | tee "$out/cfile-write-host.log"
echo 'KODI_LOCAL_CFILE_WRITE_HOST_LINK_PASS (no native/full VFS claim)'
