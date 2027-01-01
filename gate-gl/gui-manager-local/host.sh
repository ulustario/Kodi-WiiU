#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$root/../.." && pwd)"
src="$(realpath "$1")";gx="$(realpath "$2")";build="$(realpath "$3")"
work="$build/local-bundle-work";stage="$build/texture-source";gui="$build/gui-batch-source";context="$build/graphic-context-source"
common=(-std=c++17 -DTARGET_POSIX -DHAS_GL -DTARGET_WIIU -I"$root" -I"$repo/gate-gl/local-bundle" -isystem "$gui" -isystem "$stage" -isystem "$context" -isystem "$build/real-shader-source" -isystem "$build/shader-class-source" -isystem "$build/matrix-source" -isystem "$src/xbmc" -I"$repo/gate-gl/source" -I"$gx/include" -I"$work/host-prefix/include" -isystem "$work/fmt/include" -isystem "$work/spdlog/include")
g++ "${common[@]}" -Wall -Wextra -Werror -fsyntax-only "$gui/guilib/TextureManager-local.cpp" "$root/gui_manager_probe.cpp" -I"$repo/kodi-xbt-gate/source"
# Regressione CPU senza un renderer host fittizio: solo la funzione statica locale.
g++ "${common[@]}" -O2 -Wall -Wextra -Werror -ffunction-sections -fdata-sections -Wl,--gc-sections "$gui/guilib/TextureManager-local.cpp" "$root/gui_manager_host.cpp" -o "$work/gui-manager-host"
"$work/gui-manager-host"
# Wrapper reale, ownership del reader, mtime e logger in un'unica vita.
g++ "${common[@]}" -O2 -pthread -ffunction-sections -fdata-sections -Wl,--gc-sections -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL -DSPDLOG_DISABLE_DEFAULT_LOGGER -DSPDLOG_NO_TLS -DKODI_XBT_LOCAL_ONLY \
 "$stage/guilib/TextureBundle.cpp" "$stage/guilib/TextureBundleXBT.cpp" "$stage/guilib/XBTF.cpp" "$stage/guilib/XBTFReader.cpp" \
 "$stage/bundle-string-utils.cpp" "$stage/manager-string-utils.cpp" "$stage/filesystem/XbtManager.cpp" "$stage/URL-local.cpp" \
 "$stage/utils/UrlOptions.cpp" "$stage/utils/Variant.cpp" "$stage/kodi_clog_original.cpp" "$context/platform/posix/threads/RecursiveMutex.cpp" \
 "$repo/kodi-xbt-unpack-gate/tests/host_sink.cpp" "$root/wrapper_host.cpp" "$work/host-prefix/lib/liblzo2.a" -o "$work/gui-wrapper-host"
cp "$work/content/xbt-fixtures/gui-valid.xbt" "$work/gui-wrapper-host-mtime.xbt"
"$work/gui-wrapper-host" "$work/gui-wrapper-host-mtime.xbt"
