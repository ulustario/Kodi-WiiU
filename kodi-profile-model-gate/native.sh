#!/usr/bin/env bash
set -euo pipefail
src="$(realpath "$1")"
mkdir -p "$2" "$3";work="$(realpath "$2")";out="$(realpath "$3")"
here="$(cd "$(dirname "$0")" && pwd)";repo="$(cd "$here/.." && pwd)"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
python3 "$here/stage.py" "$src" "$work/staged" > "$out/source-proof.txt"
python3 "$here/stage_native.py" "$src" "$work/staged" > "$out/native-adaptation.txt"
prefix="$repo/build/kodi-settings-xml-prefix"
bash "$repo/kodi-settings-gate/build_xml_prefix.sh" wiiu "$src" "$work/xml-work" "$prefix" "$out/xml-proof"
mkdir -p "$work/fmt"
curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' https://mirrors.kodi.tv/build-deps/sources/fmt-9.1.0.tar.gz -o "$work/fmt.tar.gz"
echo "a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be  $work/fmt.tar.gz" | sha512sum -c
tar -xzf "$work/fmt.tar.gz" --strip-components=1 -C "$work/fmt"
cmake -S "$here" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
 -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" -DXML_PREFIX="$prefix" \
 -DKODI_SOURCE="$src" -DSTAGED="$work/staged" -DFMT_HEADERS="$work/fmt/include"
cmake --build "$work/gate" --parallel 2
mapfile -t files < "$work/gate/gate-files.txt"
test "${#files[@]}" = 2
python3 - "${files[0]}" "${files[1]}" "$repo" <<'PY'
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(sys.argv[3])/'gate0'))
from verify_artifacts import header
header(pathlib.Path(sys.argv[1]),False)
header(pathlib.Path(sys.argv[2]),True)
PY
"$DEVKITPPC/bin/powerpc-eabi-nm" -C "${files[0]}" > "$out/symbols.txt"
for sym in 'CProfile::Load(' 'CProfile::Save(' 'XMLUtils::GetPath(' 'XMLUtils::SetPath(' 'CURL::Decode';do
  grep -F "$sym" "$out/symbols.txt" >/dev/null
done
if grep -E 'CProfile::setDate\(\)|CDateTime::GetCurrentDateTime' "$out/symbols.txt";then exit 1;fi
cp "${files[1]}" "$out/kodi-wiiu-profile-model.rpx"
cp "$work/gate/profile-model.map" "$out/"
cp "$work/fmt/LICENSE.rst" "$out/fmt-LICENSE.rst"
(cd "$out" && sha256sum kodi-wiiu-profile-model.rpx > SHA256SUMS)
echo 'KODI_PROFILE_MODEL_NATIVE_BUILD_PASS compile/link only'
