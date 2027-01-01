#!/usr/bin/env bash
set -euo pipefail
[[ $# == 3 ]]
src="$(realpath "$1")";archives="$(realpath "$2")";mkdir -p "$3";out="$(realpath "$3")"
PIN=a3a448d26b8d560a65655dab2cd122994dc4e146
[[ "$(git -c safe.directory="$src" -C "$src" rev-parse HEAD)" == "$PIN" ]]
# Hashes from pinned Kodi dependency manifests. No headers are invented.
(cd "$archives";sha512sum -c --strict <<'PINS'
a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be  fmt-9.1.0.tar.gz
e82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666  spdlog-1.10.0.tar.gz
91bff52eed4a2dfc3f3bfdc9c672b88e7e2ffcf3c4b121540af8a4ae8c1ce05178430aa6b8000658b9bb7b4252239357250890e20ceb84b79cdfcde05154061a  pcre-8.45.tar.bz2
4bc723fd882baac090f61576aa798a3045df7877c9482b81e0c78e25e29503774240b7c34d255150ca7557d9aa8d8b113ca6fd1c1dae1362e4c0f314d8f33a51  libcdio-0.80.tar.gz
01b5c564c29f151b076ff47211404e3b203d9d12071054c11c0eca84f2bba7c3fe90936d6580f6045ea9c204435f8b19e77e56ad5fae05241d311222b898eacf  tinyxml-2.6.2_2.tar.gz
PINS
) | tee "$out/dependencies.txt"
deps="$out/deps";[[ ! -e "$deps" ]];mkdir "$deps"
for file in fmt-9.1.0.tar.gz spdlog-1.10.0.tar.gz pcre-8.45.tar.bz2 libcdio-0.80.tar.gz tinyxml-2.6.2_2.tar.gz;do tar -xf "$archives/$file" -C "$deps";done
mkdir "$deps/pcre-host"
(cd "$deps/pcre-host"; "$deps/pcre-8.45/configure" --disable-shared --enable-utf --enable-unicode-properties --disable-jit) > "$out/pcre-configure.log" 2>&1
flags=(-std=c++17 -O0 -g0 -ffunction-sections -fdata-sections -DTARGET_POSIX -DTARGET_LINUX -DTIXML_USE_STL -DSPDLOG_FMT_EXTERNAL
  -I"$src/xbmc" -I"$src/xbmc/platform/posix" -I"$src/xbmc/platform/linux"
  -I"$deps/fmt-9.1.0/include" -I"$deps/spdlog-1.10.0/include" -I"$deps/tinyxml-2.6.2_2/include"
  -I"$deps/pcre-host" -I"$deps/libcdio-0.80/include")
files=(xbmc/addons/addoninfo/AddonInfoBuilder.cpp xbmc/addons/addoninfo/AddonInfo.cpp xbmc/addons/addoninfo/AddonType.cpp xbmc/addons/AddonVersion.cpp xbmc/utils/XBMCTinyXML.cpp
  xbmc/platform/posix/filesystem/PosixFile.cpp xbmc/filesystem/IFile.cpp xbmc/filesystem/File.cpp xbmc/filesystem/FileFactory.cpp xbmc/URL.cpp xbmc/utils/AliasShortcutUtils.cpp)
printf '%s\n' "$PIN" > "$out/source-proof.txt"
for file in "${files[@]}";do
  want="$(git -c safe.directory="$src" -C "$src" ls-tree HEAD -- "$file" | awk '{print $3}')"
  actual="$(git hash-object "$src/$file")";[[ "$want" == "$actual" && "$want" =~ ^[0-9a-f]{40}$ ]]
  printf '%s  %s\n' "$actual" "$file" >> "$out/source-proof.txt"
  name="$(basename "$file" .cpp)"
  c++ "${flags[@]}" -c "$src/$file" -o "$out/$name.o" > "$out/$name.compile.log" 2>&1
  nm -uC "$out/$name.o" > "$out/$name.undefined.txt"
  printf 'KODI_ADDON_METADATA_HOST_OBJECT %s unresolved=%s\n' "$name" "$(wc -l < "$out/$name.undefined.txt")" | tee -a "$out/object-summary.txt"
done
# Compiled objects are host-only. Their unresolved Kodi services stay explicit.
echo 'KODI_ADDON_METADATA_HOST_OBJECTS_PASS count=11 link=0 runtime=0' | tee -a "$out/object-summary.txt"
