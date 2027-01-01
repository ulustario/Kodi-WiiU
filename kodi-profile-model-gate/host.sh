#!/usr/bin/env bash
set -euo pipefail
src="$(realpath "$1")"
xml1="$(realpath "$2")";xml2="$(realpath "$3")";fmt="$(realpath "$4")"
mkdir -p "$5"; out="$(realpath "$5")"
here="$(cd "$(dirname "$0")" && pwd)"
printf '%s  %s\n' \
  01b5c564c29f151b076ff47211404e3b203d9d12071054c11c0eca84f2bba7c3fe90936d6580f6045ea9c204435f8b19e77e56ad5fae05241d311222b898eacf "$xml1" \
  9c5ce8131984690df302ca3e32314573b137180ed522c92fd631692979c942372a28f697fdb3d5e56bcf2d3dc596262b724d088153f3e1d721c9536f2a883367 "$xml2" \
  a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be "$fmt" | sha512sum -c
python3 "$here/stage.py" "$src" "$out/staged" > "$out/source-proof.txt"
tmp="$(mktemp -d "$out/profile-deps.XXXXXX")"
mkdir "$tmp/xml1" "$tmp/xml2" "$tmp/fmt"
tar -xzf "$xml1" --strip-components=1 -C "$tmp/xml1"
tar -xzf "$xml2" --strip-components=1 -C "$tmp/xml2"
tar -xzf "$fmt" --strip-components=1 -C "$tmp/fmt"
for f in tinystr tinyxml tinyxmlerror tinyxmlparser;do
  g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -DTIXML_USE_STL -I"$tmp/xml1/include" -c "$tmp/xml1/src/$f.cpp" -o "$tmp/$f.o"
done
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$tmp/xml2" -c "$tmp/xml2/tinyxml2.cpp" -o "$tmp/tinyxml2.o"
g++ -std=c++17 -O2 -Wall -Wextra -Werror -Wno-unused-parameter -ffunction-sections -fdata-sections \
  -DFMT_HEADER_ONLY -DTARGET_POSIX -I"$src/xbmc" -I"$src/xbmc/platform/posix" \
  -isystem "$tmp/xml1/include" -isystem "$tmp/xml2" -isystem "$tmp/fmt/include" \
  "$src/xbmc/profiles/Profile.cpp" "$src/xbmc/utils/XMLUtils.cpp" "$out/staged/profile_helpers.cpp" "$here/test.cpp" \
  "$tmp"/*.o -Wl,--gc-sections,-Map,"$out/profile.map" -o "$out/profile-host"
nm -C "$out/profile-host" > "$out/symbols.txt"
for sym in 'CProfile::Load(' 'CProfile::Save(' 'XMLUtils::GetPath(' 'XMLUtils::SetPath(' 'CURL::Decode';do
  grep -F "$sym" "$out/symbols.txt" >/dev/null
done
if grep -E 'CProfile::setDate\(\)|CDateTime::GetCurrentDateTime' "$out/symbols.txt";then exit 1;fi
"$out/profile-host" | tee "$out/result.log"
grep -Fx 'KODI_PROFILE_MODEL_HOST_PASS checks=22 original=1 memory_only=1' "$out/result.log"
