#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]];pin="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
KODI_PY_ALLOC_TRACE=0 bash "$repo/python-core-gate/build_native.sh" "$pin" "$work/core" "$out/core"
python3 -B "$root/package.py" install --repo "$repo" --pin "$pin" --compiler "$DEVKITPPC/bin/powerpc-eabi" --wut "$DEVKITPRO/wut" --source "$work/core/target-work/Python-3.11.7" --target "$work/core/target" --package "$out/install" --commit "$head" | tee "$out/package-proof.txt"
sha256sum "$out/install/manifest.json" "$out/install/lib/libpython3.11.a" > "$out/package-sha256.txt"
# These are build artifacts only; cross-run verified cache save follows exact
# guest qualification of the RPX linked with this particular archive.
