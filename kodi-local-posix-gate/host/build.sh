#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
[[ $# == 3 || $# == 4 ]]
src="$(realpath "$1")"
archives="$(realpath "$2")"
mkdir -p "$3";out="$(realpath "$3")"
repo="$(realpath "${4:-$root/..}")"
[[ ! -e "$out/deps" && ! -e "$out/staged" ]]
(cd "$archives";sha512sum -c --strict <<'PINS'
a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be  fmt-9.1.0.tar.gz
e82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666  spdlog-1.10.0.tar.gz
91bff52eed4a2dfc3f3bfdc9c672b88e7e2ffcf3c4b121540af8a4ae8c1ce05178430aa6b8000658b9bb7b4252239357250890e20ceb84b79cdfcde05154061a  pcre-8.45.tar.bz2
4bc723fd882baac090f61576aa798a3045df7877c9482b81e0c78e25e29503774240b7c34d255150ca7557d9aa8d8b113ca6fd1c1dae1362e4c0f314d8f33a51  libcdio-0.80.tar.gz
PINS
) | tee "$out/dependencies.txt"
deps="$out/deps";mkdir "$deps"
for f in fmt-9.1.0.tar.gz spdlog-1.10.0.tar.gz pcre-8.45.tar.bz2 libcdio-0.80.tar.gz;do tar -xf "$archives/$f" -C "$deps";done
mkdir "$deps/pcre-host"
(cd "$deps/pcre-host"; "$deps/pcre-8.45/configure" --disable-shared --enable-utf --enable-unicode-properties --disable-jit) > "$out/pcre-configure.log" 2>&1
python3 -B "$root/stage_local.py" "$src" "$out/staged"
[[ "$(git hash-object "$repo/kodi-clog-gate/stage_clog.py")" == ee0c376defd8b6b61d65d48b0405b5a6ca82cb27 ]]
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$out/staged"
flags=(-std=c++17 -O1 -ffunction-sections -fdata-sections -DTARGET_POSIX -DTARGET_WIIU -DKODI_WIIU_LOCAL_VFS_TEST -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL
 -I"$out/staged" -I"$src/xbmc" -I"$src/xbmc/platform/posix" -I"$src/xbmc/platform/posix/filesystem" -I"$src/xbmc/filesystem" -I"$src/xbmc/utils"
 -I"$deps/fmt-9.1.0/include" -I"$deps/spdlog-1.10.0/include" -I"$deps/pcre-host" -I"$deps/libcdio-0.80/include")
c++ "${flags[@]}" "$out/staged/"*.cpp "$root/host/host_sink.cpp" "$root/host/test.cpp" -pthread -Wl,--gc-sections -o "$out/host-test" > "$out/host-build.log" 2>&1
nm -C "$out/host-test" > "$out/linked-symbols.txt"
for sym in 'CFileFactory::CreateLoader(CURL const&)' 'CPosixFile::Open(CURL const&)' 'CPosixFile::Read(' 'CPosixFile::Rename(' 'CURL::SetFileName(' 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()';do grep -F "$sym" "$out/linked-symbols.txt" >/dev/null;done
! grep -E 'CServiceBroker::(GetNetwork|GetVFSAddonCache|GetSettingsComponent)|CWakeOnAccess::|CPasswordManager::|CFile::(Copy|Delete|Stat)|CURL::Parse\(' "$out/linked-symbols.txt"
"$out/host-test" 2>&1 | tee "$out/host.log"
echo 'KODI_LOCAL_POSIX_HOST_LINK_PASS (no native or full CFile claim)'
