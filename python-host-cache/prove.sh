#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)";repo="$(cd "$root/.." && pwd -P)"
[[ $# == 3 ]];package="$(realpath "$1")";src="$(realpath "$2")";mkdir -p "$3";out="$(realpath "$3")";host="$package/bin/python3.11"
# Actual isolated relocated executable, not the original build directory.
"$host" -I -B -S - "$package" <<'PY'
from pathlib import Path
import hashlib,sys,sysconfig
p=Path(sys.argv[1]);assert sys.version_info[:3]==(3,11,7) and Path(sys.prefix)==p and all(Path(x).is_relative_to(p) for x in sys.path)
assert hashlib.sha256(b'x').hexdigest()=='2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881'
assert sysconfig.get_config_var('LIBS') and sysconfig.get_config_var('SYSLIBS')
print('KODI_PY_HOST_CACHE_RELOCATED_FREEZER_PASS')
PY
"$host" -I -B -S "$repo/python-core-gate/freeze_probe.py" "$src" "$repo/python-core-gate/source/offline_probe.py" "$out/frozen_probe.h" "$out/frozen-core-proof.json"
"$host" -I -B -S "$repo/python-stdlib-gate/freeze_stdlib.py" "$src" "$repo/python-stdlib-gate/source/stdlib_probe.py" "$out/frozen_stdlib.h" "$out/frozen-stdlib-proof.json"
"$host" -I -B -S "$repo/python-binary-stdlib-gate/freeze_binary.py" "$src" "$repo/python-binary-stdlib-gate/source/binary_probe.py" "$out/frozen_binary.h" "$out/frozen-binary-proof.json"
"$host" -I -B -S "$repo/python-xml-stdlib-gate/freeze_xml.py" "$src" "$repo/python-xml-stdlib-gate/source/xml_probe.py" "$out/frozen_xml.h" "$out/frozen-xml-proof.json"
(
 cd "$out"
 printf '%s\n' 'e6ce8bab64ada8179412d87d237bc2edcbb334ebe8f0290a7fdfdf015c2c3b5c  frozen-core-proof.json' \
 'a121ba94677ccacd47d96d73ec5108a823457f6ccfcdbe79e3b3cfd0decbe18f  frozen_stdlib.h' '25c93e681c753684fd46f9b9e22bab35b883a23f551cbf963fc298752fde549a  frozen-stdlib-proof.json' \
 '661d20486ae71deddc44671a78ccee0ac342685a13b290eae4759eac80cdddc5  frozen_binary.h' 'e9f7d7edeb0fd33ee0f107b72c37b102544a87727cd324cbe0513ff53d66f1eb  frozen-binary-proof.json' \
 '2ba9cd24ec9b2de619a8816aac8341fdeb9b7fd55416c3b48ec744c47e479a3f  frozen_xml.h' '0168b74a5d6ba842cdfccddacf6c01cfaf1a5030e1a827d62293af3145763893  frozen-xml-proof.json' | sha256sum -c --strict
) | tee "$out/frozen-identities.txt"
read -r -a libs <<< "$("$host" -I -B -S -c 'import sysconfig; print(sysconfig.get_config_var("LIBS"),sysconfig.get_config_var("SYSLIBS"))')"
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$package/include" -I"$out" "$repo/python-core-gate/source/main.c" "$package/lib/libpython3.11.a" "${libs[@]}" -lpthread -o "$out/host-core-probe"
"$out/host-core-probe" | tee "$out/host-core.log"
python3 -B "$repo/python-core-gate/verify_log.py" --platform linux --log "$out/host-core.log"
echo 'KODI_PY_HOST_CACHE_CORE_AND_FOUR_FREEZERS_PASS'
