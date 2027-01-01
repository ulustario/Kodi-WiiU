#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$root/../.." && pwd)"
src="$(realpath "$1")"
work="$(realpath -m "$2")"
mkdir -p "$work/proof" "$work/content/xbt-fixtures"
export LOG_CONTAINER_IMAGE="${GL_CONTAINER_IMAGE:-local-unverified}"
# Convalida prefix target già usati dagli originali, niente ricompilazione del manager.
bash "$repo/kodi-platform-log-gate/build.sh" "$src" "$work/log-work" "$work/log-proof"
cp "$work/log-proof/"{log-deps-identity.txt,installed.sha256,fmt-LICENSE.rst,spdlog-LICENSE,spdlog-patch-proof.txt,target-archive-headers.txt} "$work/proof/"
curl -fsSL --retry 2 --proto '=https' --proto-redir '=https' https://www.oberhumer.com/opensource/lzo/download/lzo-2.10.tar.gz -o "$work/lzo.tar.gz"
printf 'c0f892943208266f9b6543b3ae308fab6284c5c90e627931446fb49b4221a072  %s\n' "$work/lzo.tar.gz" | sha256sum -c
bash "$repo/kodi-xbt-manager-gate/build_lzo_prefix.sh" "$work/lzo.tar.gz" "$work/lzo-work" "$work/proof/lzo"
tar -xzf "$work/lzo.tar.gz" -C "$work"
mkdir -p "$work/host-lzo"
(cd "$work/host-lzo" && "$work/lzo-2.10/configure" --disable-shared --enable-static --disable-asm --prefix="$work/host-prefix" && make -j2 && make install)
# Host headers originali conformi ai pin target.
for dep in fmt spdlog;do mkdir -p "$work/$dep";done
curl -fsSL --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/fmt-9.1.0.tar.gz -o "$work/fmt.tar.gz"
curl -fsSL --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/spdlog-1.10.0.tar.gz -o "$work/spdlog.tar.gz"
printf 'a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be  %s\ne82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666  %s\n' "$work/fmt.tar.gz" "$work/spdlog.tar.gz" | sha512sum -c
tar -xzf "$work/fmt.tar.gz" --strip-components=1 -C "$work/fmt"
tar -xzf "$work/spdlog.tar.gz" --strip-components=1 -C "$work/spdlog"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -I"$work/host-prefix/include" "$repo/kodi-xbt-unpack-gate/tests/compress.cpp" "$work/host-prefix/lib/liblzo2.a" -o "$work/compress"
"$work/compress" "$work/stripes.lzo"
printf 'dab43a9fdc3c74fc7b1bd2271e2059a8313bd858e17dd13e056792fd5da2fa9b  %s\n' "$work/stripes.lzo" | sha256sum -c
python3 -B "$repo/kodi-xbt-gate/generate_fixtures.py" "$work/content/xbt-fixtures"
python3 -B "$repo/kodi-xbt-unpack-gate/generate_fixtures.py" "$work/stripes.lzo" "$work/content/xbt-fixtures"
python3 -B "$root/fixtures.py" "$work/stripes.lzo" "$work/content/xbt-fixtures"
(cd "$work/content/xbt-fixtures" && LC_ALL=C sha256sum *.xbt) > "$work/proof/fixtures.sha256"
test "$(wc -l < "$work/proof/fixtures.sha256")" -eq 20
