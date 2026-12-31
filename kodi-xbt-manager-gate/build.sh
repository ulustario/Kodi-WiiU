#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]]
src="$(realpath "$1")"
work="$(realpath -m "$2")"
out="$(realpath -m "$3")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "$head" =~ ^[0-9a-f]{40}$ ]]
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$head" == "${GITHUB_SHA:?}" && "$(realpath "${GITHUB_WORKSPACE:?}")" == "$repo" ]]
fi
pin=a3a448d26b8d560a65655dab2cd122994dc4e146
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == "$pin" ]]
mkdir -p "$work" "$out/content/xbt-fixtures"
# Riuso il lettore e la diagnostica CLog originali gia' collaudati; il
# sorgente e le dipendenze devono superare gli stessi verificatori.
git -c safe.directory="$src" -C "$src" rev-parse HEAD >/dev/null
# stage_xbt precedente invoca git senza opzione safe.directory: la
# configurazione e' solo per questo processo e il checkout esatto.
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$src"
python3 -B "$repo/kodi-xbt-gate/stage_xbt.py" "$src" "$work/stage" "$out"
python3 -B "$repo/kodi-xbt-unpack-gate/stage_unpack.py" "$src" "$work/stage" "$out"
python3 -B "$repo/kodi-critical-gate/stage_critical.py" "$src" "$work/stage" "$out/critical-source-proof.txt"
python3 -B "$root/stage_manager.py" "$src" "$work/stage" "$out/manager-source-proof.txt"
python3 -B "$repo/kodi-clog-gate/stage_clog.py" "$src" "$work/stage"
cp "$work/stage/clog-source-proof.txt" "$out/"
bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/prior-work" "$work/prior-proof"
cp "$work/prior-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt,Kodi-LICENSE.md,Kodi-GPL-2.0-or-later,FMT-VERSION,SPDLOG-VERSION} "$out/"
logprefix="$repo/build/kodi-platform-log-prefix"
lzo_sha=c0f892943208266f9b6543b3ae308fab6284c5c90e627931446fb49b4221a072
fmt_sha=a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be
spdlog_sha=e82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666
tmp="$(mktemp -d "$work/deps.XXXXXX")"
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://www.oberhumer.com/opensource/lzo/download/lzo-2.10.tar.gz -o "$tmp/lzo.tar.gz"
printf '%s  %s\n' "$lzo_sha" "$tmp/lzo.tar.gz" | sha256sum -c
for dep in fmt spdlog; do mkdir "$tmp/$dep"; done
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/fmt-9.1.0.tar.gz -o "$tmp/fmt.tar.gz"
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/spdlog-1.10.0.tar.gz -o "$tmp/spdlog.tar.gz"
printf '%s  %s\n' "$fmt_sha" "$tmp/fmt.tar.gz" "$spdlog_sha" "$tmp/spdlog.tar.gz" | sha512sum -c
tar -xzf "$tmp/lzo.tar.gz" -C "$tmp"
tar -xzf "$tmp/fmt.tar.gz" --strip-components=1 -C "$tmp/fmt"
tar -xzf "$tmp/spdlog.tar.gz" --strip-components=1 -C "$tmp/spdlog"
cp "$tmp/lzo-2.10/COPYING" "$out/LZO-COPYING"
cp "$tmp/fmt/LICENSE.rst" "$out/host-fmt-LICENSE.rst"
cp "$tmp/spdlog/LICENSE" "$out/host-spdlog-LICENSE"
mkdir "$tmp/host"
hostprefix="$tmp/host-install"; lzoprefix="$repo/build/kodi-lzo-prefix"
(cd "$tmp/host" && "$tmp/lzo-2.10/configure" --disable-shared --enable-static --disable-asm --prefix="$hostprefix" && make -j"$(nproc)" && make install)
bash "$root/build_lzo_prefix.sh" "$tmp/lzo.tar.gz" "$work/lzo-cache-work" "$out/lzo-cache-proof"
tool="$DEVKITPPC/bin/powerpc-eabi-"
export PATH="$DEVKITPPC/bin:$PATH"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -I"$hostprefix/include" "$repo/kodi-xbt-unpack-gate/tests/compress.cpp" "$hostprefix/lib/liblzo2.a" -o "$work/compress"
"$work/compress" "$work/stripes.lzo"
printf 'dab43a9fdc3c74fc7b1bd2271e2059a8313bd858e17dd13e056792fd5da2fa9b  %s\n' "$work/stripes.lzo" | sha256sum -c
python3 -B "$repo/kodi-xbt-gate/generate_fixtures.py" "$out/content/xbt-fixtures"
python3 -B "$repo/kodi-xbt-unpack-gate/generate_fixtures.py" "$work/stripes.lzo" "$out/content/xbt-fixtures" > "$out/fixtures.sha256"
(cd "$out/content/xbt-fixtures" && sha256sum -c "$out/fixtures.sha256")
# Host usa vera CRecursiveMutex POSIX, reale CLog e LZO upstream.
g++ -std=c++17 -O2 -pthread -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS -DTARGET_POSIX -DKODI_XBT_LOCAL_ONLY \
 -I"$work/stage" -I"$src/xbmc" -isystem "$tmp/fmt/include" -isystem "$tmp/spdlog/include" -I"$hostprefix/include" \
 -I"$repo/kodi-xbt-gate/source" -I"$repo/kodi-xbt-unpack-gate/source" -I"$root/source" \
 "$work/stage/guilib/XBTF.cpp" "$work/stage/guilib/XBTFReader.cpp" "$work/stage/guilib/TextureBundleXBT.cpp" \
 "$repo/kodi-xbt-gate/source/reader_probe.cpp" "$repo/kodi-xbt-unpack-gate/source/unpack_probe.cpp" "$work/stage/kodi_clog_original.cpp" \
 "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" "$work/stage/platform/posix/threads/RecursiveMutex.cpp" \
 "$work/stage/filesystem/XbtManager.cpp" "$work/stage/URL-local.cpp" "$work/stage/utils/Variant.cpp" \
 "$work/stage/utils/UrlOptions.cpp" "$work/stage/manager-string-utils.cpp" "$root/source/manager_probe.cpp" "$root/tests/host_main.cpp" \
 "$hostprefix/lib/liblzo2.a" -o "$work/manager-host"
"$work/manager-host" "$out/content/xbt-fixtures" | tee "$out/host.log"
python3 -B "$root/tests/oracle.py" --self-test
python3 -B "$root/tests/oracle.py" "$out/host.log"
cmake -S "$root" -B "$work/native" -G Ninja -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DCMAKE_BUILD_TYPE=Release \
 -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DKODI_STAGE="$work/stage" -DKODI_SOURCE="$src" -DLOG_PREFIX="$logprefix" -DLZO_PREFIX="$lzoprefix" \
 -Dfmt_DIR="$logprefix/lib/cmake/fmt" -Dspdlog_DIR="$logprefix/lib/cmake/spdlog"
python3 -B - "$work/native/compile_commands.json" "$out/target-compile-flags.txt" <<'PY'
import json,shlex,sys
from pathlib import Path
rows=json.loads(Path(sys.argv[1]).read_text())
matches=[r for r in rows if r["file"].endswith("/filesystem/XbtManager.cpp")]
assert len(matches)==1
args=matches[0].get("arguments") or shlex.split(matches[0]["command"])
required=("-DKODI_XBT_LOCAL_ONLY","-DWORDS_BIGENDIAN","-DTARGET_POSIX")
assert all(any(a==f or a.startswith(f+"=") for a in args) for f in required)
Path(sys.argv[2]).write_text("\n".join(required)+"\n")
PY
cmake --build "$work/native" --parallel "$(nproc)"
mapfile -t output_files < "$work/native/gate-files.txt"
[[ "${#output_files[@]}" == 2 && -f "${output_files[0]}" && -f "${output_files[1]}" ]]
cp "${output_files[1]}" "$out/kodi-wiiu-xbt-manager-gate.rpx"
"${tool}nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
# Il metodo usa il template Log e GetInstance, non GetLogger; --gc-sections
# elimina le funzioni non invocate. Verifica entrambi gli overload reali.
for symbol in 'CXbtManager::GetReader' 'CXbtManager::Release' 'CXbtManager::GetFiles' 'CXbtManager::HasFiles' \
 'CURL::SetFileName' 'CURL::SetProtocol' 'CURL::Decode' 'CURL::Encode' 'CUrlOptions::AddOptions' 'CVariant::asString' \
 'OSInitMutex' 'OSLockMutex' 'OSUnlockMutex' \
 'CTextureBundleXBT::UnpackFrame' 'CXBTFReader::Load' \
 'CServiceBroker::CreateLogging()' 'CServiceBroker::DestroyLogging()' \
 'CLog::GetInstance()' 'CLog::Log<>' 'CLog::Log<unsigned long long, unsigned long long>' \
 'CLog::FormatLineBreaks' 'IPlatformLog::CreatePlatformLog()' 'WiiUConsoleSink::sink_it_' \
 'lzo1x_decompress_safe' '__lzo_init_v2'; do
 grep -F "$symbol" "$out/linked-symbols.txt" >/dev/null
done
# Nessun corpo Parse/Get completo o stub VFS nel gate locale.
if grep -Fq 'CURL::Parse(' "$out/linked-symbols.txt" || grep -Fq 'CURL::Get()' "$out/linked-symbols.txt";then
 echo "Chiusura URL oltre il confine locale inattesa" >&2;exit 1
fi
printf '%s\n' "https://github.com/xbmc/xbmc/tree/$pin" "https://github.com/ulustario/Kodi-WiiU/tree/$head" > "$out/source-pins.txt"
printf '%s\n' "$head" > "$out/source-commit.txt"
(cd "$out" && sha256sum kodi-wiiu-xbt-manager-gate.rpx > SHA256SUMS)
echo 'KODI_XBT_MANAGER_NATIVE_BUILD_PASS (guest non ancora verificato)'
