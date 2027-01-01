#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 4 ]]
src="$(realpath "$1")";wut="$(realpath "$2")";mkdir -p "$3" "$4";work="$(realpath "$3")";out="$(realpath "$4")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == a3a448d26b8d560a65655dab2cd122994dc4e146 ]]
[[ "$(git -c safe.directory="$wut" -C "$wut" rev-parse HEAD)" == 0e216c360a305f2fa9ff7eca948132204bfc13ae ]]
printf '%s\n' "$head" > "$out/source-commit.txt"
dkp-pacman -Q devkitPPC wut devkitppc-newlib > "$out/toolchain.txt"
grep -Fx 'wut 1.9.2-1' "$out/toolchain.txt"
[[ "$(git hash-object "$repo/kodi-clog-gate/stage_clog.py")" == ee0c376defd8b6b61d65d48b0405b5a6ca82cb27 ]]
python3 -B "$repo/kodi-local-posix-gate/stage_local.py" "$src" "$work/staged"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/staged"
python3 -B "$repo/kodi-local-cfile-gate/stage_cfile.py" "$src" "$work/staged"
python3 -B "$root/stage_write.py" "$src" "$work/staged"
cp "$work/staged/"{source-proof.txt,clog-source-proof.txt,cfile-source-proof.txt,cfile-write-source-proof.txt} "$out/"
mkdir "$work/wut-proof"
python3 -B "$repo/wut-fsa-stat-gate/prepare_source.py" "$wut" "$work/wut-staged" "$work/wut-proof"
cp -r "$work/wut-proof" "$out/"
printf '%s\n' 'c053b5deeedea89df7be217bda1f24ecfb87df02e97531b88c1ac5138bda0617  '"$DEVKITPRO/wut/include/coreinit/filesystem.h" \
 '063236668a6d1c721fe83cd15b0dab87f3f281cbc248aaee434ece5ffa1223dd  '"$DEVKITPRO/wut/include/coreinit/filesystem_fsa.h" | sha256sum -c --strict | tee "$out/abi-source-proof.txt"
# PCRE and libcdio supply original transitive *headers* only. No target library or service stub.
mkdir "$work/headers";cd "$work/headers"
for f in pcre-8.45.tar.bz2 libcdio-0.80.tar.gz;do curl --fail --retry 3 --location --proto '=https' -o "$f" "https://mirrors.kodi.tv/build-deps/sources/$f";done
sha512sum -c --strict <<'PINS' | tee "$out/header-inputs.txt"
91bff52eed4a2dfc3f3bfdc9c672b88e7e2ffcf3c4b121540af8a4ae8c1ce05178430aa6b8000658b9bb7b4252239357250890e20ceb84b79cdfcde05154061a  pcre-8.45.tar.bz2
4bc723fd882baac090f61576aa798a3045df7877c9482b81e0c78e25e29503774240b7c34d255150ca7557d9aa8d8b113ca6fd1c1dae1362e4c0f314d8f33a51  libcdio-0.80.tar.gz
PINS
tar -xf pcre-8.45.tar.bz2;tar -xf libcdio-0.80.tar.gz
mkdir pcre-host
(cd pcre-host; ../pcre-8.45/configure --disable-shared --enable-utf --enable-unicode-properties --disable-jit) > "$out/pcre-configure.log" 2>&1
cd "$repo"
bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/prior-work" "$work/prior-proof"
cp "$work/prior-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/"
prefix="$repo/build/kodi-platform-log-prefix"
ppc="$DEVKITPPC/bin/powerpc-eabi"
"$ppc-nm" --defined-only "$DEVKITPRO/wut/lib/libwut.a" > "$out/wut-original-archive-symbols.txt"
grep -Eq '^[[:xdigit:]]+[[:space:]]+T[[:space:]]+__wut_fsa_translate_stat$' "$out/wut-original-archive-symbols.txt"
cmake -S "$root/native" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" \
 -DREPO="$repo" -DKODI_SOURCE="$src" -DKODI_STAGE="$work/staged" -DPATCHED_STAGE="$work/wut-staged" \
 -DLOG_PREFIX="$prefix" -DHEADER_STAGE="$work/headers" -DCMAKE_PREFIX_PATH="$prefix"
cmake --build "$work/gate" --parallel "$(nproc)" 2>&1 | tee "$out/native-link.log"
mapfile -t output_files < "$work/gate/gate-files.txt";[[ ${#output_files[@]} == 2 ]]
"$ppc-readelf" -h "${output_files[0]}" > "$out/target-elf.txt"
grep -F ELF32 "$out/target-elf.txt";grep -F 'big endian' "$out/target-elf.txt";grep -F PowerPC "$out/target-elf.txt"
"$ppc-nm" -C --defined-only "${output_files[0]}" > "$out/linked-symbols.txt"
for sym in 'CFile::OpenForWrite(CURL const&' 'CFile::OpenForWrite(std::' 'CFile::Exists(CURL const&' 'CFile::Exists(std::' 'CFile::Delete(CURL const&' 'CFile::Delete(std::' 'CFile::Rename(CURL const&' 'CFile::Rename(std::' 'CFile::Write(' 'CFile::Open(CURL const&' 'CFile::LoadFile(CURL const&' 'CFile::Read(' 'CFile::Seek(' 'CFile::Close()' 'BitstreamStats::AddSampleBytes(' 'CurrentHostCounter()' 'typeinfo for XbmcCommons::Exception' 'CFileFactory::CreateLoader(CURL const&)' 'CPosixFile::Open(CURL const&)' 'CPosixFile::Read(' 'CPosixFile::Rename(' 'CURL::SetFileName(' 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()';do grep -F "$sym" "$out/linked-symbols.txt" >/dev/null;done
! grep -E 'CServiceBroker::(GetNetwork|GetVFSAddonCache|GetSettingsComponent|GetAppComponents)|CWakeOnAccess::|CPasswordManager::|g_directoryCache|URIUtils::SubstitutePath|CFileCache::|CFile::Copy|CURL::Parse\(' "$out/linked-symbols.txt"
for sym in __wut_fsa_translate_stat __wut_fsa_translate_stat_mode __wut_fsa_translate_error WHBMountSdCard WHBUnmountSdCard stat fstat lseek open close read write fsync rename unlink mkdir rmdir;do
  [[ $(grep -Ec "^[[:xdigit:]]+[[:space:]]+T[[:space:]]+$sym$" "$out/linked-symbols.txt") == 1 ]] || { echo "Missing or ambiguous genuine symbol $sym";exit 1; }
done
map="$work/gate/kodi-local-cfile-write.map"
grep -F '/wut-staged/libraries/wutdevoptab/devoptab_fsa_utils.cpp.o' "$map" > "$out/corrected-linked-object.txt" || grep -F '/wut-staged/libraries/wutdevoptab/devoptab_fsa_utils.o' "$map" > "$out/corrected-linked-object.txt"
if grep -E 'libwut\.a\([^)]*devoptab_fsa_utils[^)]*\)' "$map";then echo 'Original utils archive member unexpectedly selected';exit 1;fi
cp "$map" "$out/";cp "${output_files[1]}" "$out/kodi-wiiu-local-cfile-write.rpx"
(cd "$out" && sha256sum kodi-wiiu-local-cfile-write.rpx > SHA256SUMS)
# Exact shared synthetic SD fixture set is only for mounting isolated Cemu image;
# the Kodi file gate writes and reads its own private 64-byte pattern.
python3 -B "$repo/kodi-local-file-playback-gate/generate_fixtures.py" "$repo/ffcodec-mp4-gate/source/fixture_mp4.h" "$out/sd-fixtures"
(cd "$out/sd-fixtures" && sha256sum sample.mp4 tiny.mp4 malformed.mp4 oversize.mp4 > "$out/sd-fixtures.sha256")
echo 'KODI_LOCAL_CFILE_WRITE_NATIVE_BUILD_PASS (native execution not tested)'
