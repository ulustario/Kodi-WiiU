#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
if [[ $# != 3 ]]; then
    echo "Uso: bash kodi-platform-log-gate/build.sh <Kodi-pinned> <work-dir> <artifact-dir>" >&2
    exit 2
fi
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)"
out="$(cd "$3" && pwd -P)"
prefix="$repo/build/kodi-platform-log-prefix"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
[[ "$work" != "$prefix" && "$out" != "$prefix" ]]
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
pin=a3a448d26b8d560a65655dab2cd122994dc4e146
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == "$pin" ]]
verify_blob() {
    local path="$1" sha="$2"
    [[ "$(git -C "$src" hash-object "$path")" == "$sha" ]] || {
        echo "Blob originale diverso: $path" >&2; return 1;
    }
}
verify_blob xbmc/utils/IPlatformLog.h 6ccf98d33480f45fdd987eed248b2f8ec63c4cac
verify_blob tools/depends/target/fmt/FMT-VERSION f887185bd7c6132dfa0add055f69ee406abb3e76
verify_blob tools/depends/target/spdlog/SPDLOG-VERSION 297caea1ba38993890d502db44f6aea36e905484
cp "$src/LICENSE.md" "$out/Kodi-LICENSE.md"
cp "$src/LICENSES/GPL-2.0-or-later" "$out/Kodi-GPL-2.0-or-later"
cp "$src/tools/depends/target/fmt/FMT-VERSION" "$src/tools/depends/target/spdlog/SPDLOG-VERSION" "$out/"
fmt_sha=a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be
spdlog_sha=e82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666
grep -Fxq "SHA512=$fmt_sha" "$src/tools/depends/target/fmt/FMT-VERSION"
grep -Fxq "SHA512=$spdlog_sha" "$src/tools/depends/target/spdlog/SPDLOG-VERSION"
tool="$DEVKITPPC/bin/powerpc-eabi-"
[[ "$("${tool}g++" -dumpmachine)" == powerpc-eabi ]]
identity="$work/identity.txt"
{
    printf 'source=%s\nfmt_sha512=%s\nspdlog_sha512=%s\n' "$pin" "$fmt_sha" "$spdlog_sha"
    printf 'declared_container=%s\ninstall_prefix=%s\n' "${LOG_CONTAINER_IMAGE:-local-unverified}" "$prefix"
    printf 'fmt_options=FMT_OS=OFF FMT_TEST=OFF FMT_DOC=OFF static\n'
    printf 'spdlog_options=FMT_EXTERNAL=ON DISABLE_DEFAULT_LOGGER=ON NO_TLS=ON static\n'
    "${tool}g++" --version
    dkp-pacman -Q devkitPPC wut wut-tools wiiu-cmake devkitppc-newlib
    sha256sum "$root/build.sh" "$root/patch_spdlog.py" "${tool}gcc" "${tool}g++" "${tool}ar" "${tool}ld" \
        "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPRO/wut/share/wut.specs" "$DEVKITPRO/wut/share/wut.ld"
} > "$identity"
cp "$identity" "$out/log-deps-identity.txt"
printf '%s\n' "$head" > "$out/source-commit.txt"
validate_prefix() {
    [[ -s "$prefix/lib/libfmt.a" && -s "$prefix/lib/libspdlog.a" &&
        -s "$prefix/include/fmt/format.h" && -s "$prefix/include/spdlog/spdlog.h" &&
        -s "$prefix/lib/cmake/fmt/fmt-config.cmake" && -s "$prefix/lib/cmake/spdlog/spdlogConfig.cmake" &&
        -s "$prefix/metadata/installed.sha256" && -s "$prefix/metadata/spdlog-patch-proof.txt" ]] || return 1
    cmp -s "$identity" "$prefix/metadata/identity.txt" || return 1
    grep -Fxq "source_blob=c3bf691ca2e55102546776b4fd37bd6b63ed212f" "$prefix/metadata/spdlog-patch-proof.txt" || return 1
    grep -Fxq "patched_blob=24c215f28ddb3d815becca382d047822572aa1d0" "$prefix/metadata/spdlog-patch-proof.txt" || return 1
    (cd "$prefix" && find . -type f ! -path './metadata/installed.sha256' -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) > "$work/actual-installed.sha256" || return 1
    cmp -s "$work/actual-installed.sha256" "$prefix/metadata/installed.sha256" || return 1
    "${tool}readelf" -h "$prefix/lib/libfmt.a" "$prefix/lib/libspdlog.a" > "$out/target-archive-headers.txt" || return 1
    awk '/Class:/{n++; if($0 !~ /ELF32/)bad=1}
         /Data:/{if($0 !~ /big endian/)bad=1}
         /Machine:/{if($0 !~ /PowerPC/)bad=1}
         END{exit(n==0||bad)}' "$out/target-archive-headers.txt"
}
if validate_prefix; then
    echo KODI_WIIU_PLATFORM_LOG_LIBRARY_CACHE_VALID
else
    if [[ -e "$prefix" ]]; then
        rejected="$(mktemp -d "$work/rejected-prefix.XXXXXX")"
        mv "$prefix" "$rejected/prefix"
    fi
    mkdir -p "$prefix"
    tmp="$(mktemp -d "$work/log-deps.XXXXXX")"
    mkdir "$tmp/fmt" "$tmp/spdlog"
    curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' \
        https://mirrors.kodi.tv/build-deps/sources/fmt-9.1.0.tar.gz -o "$tmp/fmt.tar.gz"
    curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' \
        https://mirrors.kodi.tv/build-deps/sources/spdlog-1.10.0.tar.gz -o "$tmp/spdlog.tar.gz"
    printf '%s  %s\n' "$fmt_sha" "$tmp/fmt.tar.gz" | sha512sum -c -
    printf '%s  %s\n' "$spdlog_sha" "$tmp/spdlog.tar.gz" | sha512sum -c -
    tar -xzf "$tmp/fmt.tar.gz" --strip-components=1 -C "$tmp/fmt"
    tar -xzf "$tmp/spdlog.tar.gz" --strip-components=1 -C "$tmp/spdlog"
    python3 -B "$root/patch_spdlog.py" "$tmp/spdlog" | tee "$out/spdlog-patch-proof.txt"
    common=(-G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_STANDARD=17
        -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib
        -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
        -DBUILD_SHARED_LIBS=OFF)
    cmake -S "$tmp/fmt" -B "$tmp/fmt-build" "${common[@]}" \
        -DFMT_DOC=OFF -DFMT_TEST=OFF -DFMT_INSTALL=ON -DFMT_OS=OFF
    cmake --build "$tmp/fmt-build" --parallel "$(nproc)"
    cmake --install "$tmp/fmt-build"
    cmake -S "$tmp/spdlog" -B "$tmp/spdlog-build" "${common[@]}" \
        -Dfmt_DIR="$prefix/lib/cmake/fmt" -DCMAKE_PREFIX_PATH="$prefix" \
        -DSPDLOG_FMT_EXTERNAL=ON -DSPDLOG_BUILD_SHARED=OFF -DSPDLOG_BUILD_EXAMPLE=OFF \
        -DSPDLOG_BUILD_TESTS=OFF -DSPDLOG_BUILD_BENCH=OFF -DSPDLOG_INSTALL=ON \
        -DSPDLOG_DISABLE_DEFAULT_LOGGER=ON -DSPDLOG_NO_TLS=ON
    cmake --build "$tmp/spdlog-build" --parallel "$(nproc)"
    cmake --install "$tmp/spdlog-build"
    mkdir -p "$prefix/metadata"
    cp "$identity" "$prefix/metadata/identity.txt"
    cp "$out/spdlog-patch-proof.txt" "$prefix/metadata/"
    cp "$tmp/fmt/LICENSE.rst" "$prefix/metadata/fmt-LICENSE.rst"
    cp "$tmp/spdlog/LICENSE" "$prefix/metadata/spdlog-LICENSE"
    (cd "$prefix" && find . -type f ! -path './metadata/installed.sha256' -print0 | LC_ALL=C sort -z | xargs -0 sha256sum) > "$prefix/metadata/installed.sha256"
    validate_prefix || { echo "Target prefix non valido" >&2; exit 1; }
    echo KODI_WIIU_PLATFORM_LOG_LIBRARY_BUILD_VALID
fi
validate_prefix
cp "$prefix/metadata/"{installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt} "$out/"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DLOG_PREFIX="$prefix" -DKODI_SOURCE="$src" -Dfmt_DIR="$prefix/lib/cmake/fmt" \
    -Dspdlog_DIR="$prefix/lib/cmake/spdlog" -DCMAKE_PREFIX_PATH="$prefix" \
    -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-platform-log-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-platform-log-gate.wuhb"
cp "$work/gate/kodi-platform-log-gate.map" "$out/"
(cd "$out" && sha256sum kodi-wiiu-platform-log-gate.rpx kodi-wiiu-platform-log-gate.wuhb > SHA256SUMS)
"${tool}nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in 'IPlatformLog::CreatePlatformLog()' 'spdlog::logger::sink_it_' 'fmt::v9::vformat'; do
    grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
size_kib="$(du -sk "$prefix" | cut -f1)"
echo "KODI_WIIU_PLATFORM_LOG_PREFIX_KIB=$size_kib"
if (( size_kib <= 131072 )); then
    echo KODI_WIIU_PLATFORM_LOG_CACHE_SAVE_ELIGIBLE
    if [[ -n "${GITHUB_OUTPUT:-}" ]]; then printf 'cache_eligible=true\n' >> "$GITHUB_OUTPUT"; fi
fi
echo "KODI_WIIU_PLATFORM_LOG_BUILD_PASS (native execution not tested)"
