#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)";repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]];pin="$(realpath "$1")";mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)";[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
KODI_PY_ALLOC_TRACE=0 KODI_PY_RUN_STDLIB=0 bash "$repo/python-core-gate/build_host.sh" "$pin" "$work/core" "$out/original"
python3 -B "$root/package.py" install --repo "$repo" --pin "$pin" --source "$work/core/Python-3.11.7" --build "$work/core/host" --package "$work/install" --commit "$head" | tee "$out/package-proof.txt"
# Verify genuine original core and all four existing exact frozen identities
# through the installed stripped relocation, independently of the original path.
bash "$root/prove.sh" "$work/install" "$work/core/Python-3.11.7" "$out/relocated"
manifest=$(sha256sum "$work/install/manifest.json" | cut -d' ' -f1)
python3 -B "$root/package.py" verify --repo "$repo" --pin "$pin" --package "$work/install" --manifest-sha "$manifest" | tee "$out/package-post-proof.txt"
# Archive preserves the executable permission through Actions artifact
# transport; only installed bytes, never host build temporaries, are packed.
cp "$work/install/manifest.json" "$out/manifest.json"
tar -C "$work" -czf "$out/host-installed.tar.gz" install
sha256sum "$out/manifest.json" "$work/install/lib/libpython3.11.a" "$out/host-installed.tar.gz" > "$out/package-sha256.txt"

echo 'KODI_PY_HOST_CACHE_PACKAGE_PROOF_PASS (host build tools only; cache not yet saved)'
