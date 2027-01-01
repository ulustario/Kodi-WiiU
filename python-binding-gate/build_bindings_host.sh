#!/usr/bin/env bash
set -euo pipefail
# Build original Kodi API bindings on Linux host, not a Wii U runtime port.
[[ $# == 5 ]] || { echo "Uso: $0 KODI_ROOT CPYTHON_SOURCE CPYTHON_HOST_BUILD WORK OUT" >&2; exit 2; }
kodi="$(realpath "$1")"; psrc="$(realpath "$2")"; pbuild="$(realpath "$3")"
mkdir -p "$4" "$5"; work="$(realpath "$4")"; out="$(realpath "$5")"
[[ "$work" != "$out" ]]
[[ "$(git -C "$kodi" rev-parse HEAD)" == a3a448d26b8d560a65655dab2cd122994dc4e146 ]]
git -C "$kodi" diff --quiet HEAD -- xbmc/interfaces tools/codegenerator tools/depends/native/swig tools/depends/target/fmt tools/depends/target/spdlog
"$pbuild/python" -I -S -c 'import sys; assert sys.version_info[:3]==(3,11,7); print(sys.version)' | tee "$out/cpython-version.txt"
# Exact Kodi upstream release archive hashes: do not trust a matching filename.
fetch() {
  local name="$1" hash="$2"
  if [[ ! -f "$work/$name" ]]; then
    curl -fsSL --retry 2 --connect-timeout 30 --max-time 300 "https://mirrors.kodi.tv/build-deps/sources/$name" -o "$work/$name.part"
    printf '%s  %s\n' "$hash" "$work/$name.part" | sha512sum -c --strict -
    mv "$work/$name.part" "$work/$name"
  fi
  printf '%s  %s\n' "$hash" "$work/$name" | sha512sum -c --strict -
}
fetch swig-4.2.0.tar.gz b7f508b25bc6e882ed6123f6c7ad12b02a7b74de09ac6e5789968e9c2f51407d1e3dafd5ea495087b4fb0f447ecce17e6070471479c67c4265166d8342a10862
fetch apache-groovy-binary-4.0.26.zip 60d1aea85008a438a9498178dc2137385653f1ea294e7e257959e9e0f94382e160e217e1090047c2a944e328cf46e8ebcfc4b015f7d0cb9f2fcf9d880c6c1344
fetch commons-lang3-3.17.0-bin.tar.gz 8927a406a1bd084b548f89cf15fe4bc7567dcaa50ae8abae54e9c883c1574c648fcc8ad6c3abaa381dfbdf1801727ac5e6c4572063203a1dfac293d122282f05
fetch commons-text-1.13.0-bin.tar.gz a51667463e88b2d017c3baebb9bbe42c4e50cba96ffe19c89680e82002a4db8b9007daff75f8dbf8bf3725be13a3f03f3c2bc4e1f11e8e02dcab4408abdb44a1
fetch fmt-9.1.0.tar.gz a18442042722dd48e20714ec034a12fcc0576c9af7be5188586970e2edf47529825bdc99af366b1d5891630c8dbf6f63bfa9f012e77ab3d3ed80d1a118e3b2be
fetch spdlog-1.10.0.tar.gz e82ec0a0c813ed2f1c8a31a0f21dbb733d0a7bd8d05284feae3bd66040bc53ad47a93b26c3e389c7e5623cfdeba1854d690992c842748e072aab3e6e6ecc5666
# Use a fresh extraction directory, never a previously edited dependency tree.
extract="$(mktemp -d "$work/extract.XXXXXX")"
for f in swig-4.2.0.tar.gz commons-lang3-3.17.0-bin.tar.gz commons-text-1.13.0-bin.tar.gz fmt-9.1.0.tar.gz spdlog-1.10.0.tar.gz; do
  tar -xf "$work/$f" -C "$extract"
done
unzip -q "$work/apache-groovy-binary-4.0.26.zip" -d "$extract"
mkdir -p "$extract/swig-build"
(
  cd "$extract/swig-build"
  ../swig-4.2.0/configure --prefix="$extract/swig-install"
  make -j"${KODI_BINDINGS_JOBS:-4}"
  make install
) > "$out/swig-build.log" 2>&1
swig="$extract/swig-install/bin/swig"
"$swig" -version | tee "$out/swig-version.txt"
java -version 2> "$out/java-version.txt"
g++ --version > "$out/compiler-version.txt"
cp="$extract/groovy-4.0.26/lib/*:$extract/commons-lang3-3.17.0/*:$extract/commons-text-1.13.0/*:$kodi/tools/codegenerator:$kodi/xbmc/interfaces/python"
# Exact official SWIG XML and Groovy generator command, no mock API modules.
cd "$out"
for f in AddonModuleXbmc AddonModuleXbmcaddon; do
  "$swig" -w401 -c++ -o "$f.i.xml" -xml -I"$kodi/xbmc" "$kodi/xbmc/interfaces/swig/$f.i" > "$f.swig.log" 2>&1
  java --add-opens java.base/java.util=ALL-UNNAMED --add-opens java.base/java.util.regex=ALL-UNNAMED \
    --add-opens java.base/java.io=ALL-UNNAMED --add-opens java.base/java.lang=ALL-UNNAMED --add-opens java.base/java.net=ALL-UNNAMED \
    -cp "$cp" groovy.ui.GroovyMain "$kodi/tools/codegenerator/Generator.groovy" "$f.i.xml" \
    "$kodi/xbmc/interfaces/python/PythonSwig.cpp.template" "$f.i.cpp" > "$f.groovy.log" 2>&1
  grep -q 'PyObject \*PyInit_Module_' "$f.i.cpp"
  g++ -std=c++17 -O1 -Wno-cast-function-type -DTARGET_POSIX -DTARGET_LINUX -DSPDLOG_FMT_EXTERNAL \
    -I"$kodi/xbmc" -I"$kodi/xbmc/platform/posix" -I"$kodi/xbmc/cores/VideoPlayer" \
    -I"$pbuild" -I"$psrc/Include" -I"$extract/fmt-9.1.0/include" -I"$extract/spdlog-1.10.0/include" \
    -c "$f.i.cpp" -o "$f.o" > "$f.compile.log" 2>&1
  nm -C --defined-only "$f.o" > "$f.defined.txt"
  nm -C -u "$f.o" > "$f.undefined.txt"
  module="$(printf '%s' "${f#AddonModule}" | tr '[:upper:]' '[:lower:]')"
  grep -Eq "[[:space:]]T PythonBindings::PyInit_Module_${module}\\(\\)$" "$f.defined.txt"
  grep -q ' U XBMCAddon::' "$f.undefined.txt"
  grep -q ' U Py' "$f.undefined.txt"
  echo "KODI_BINDING_HOST_OBJECT_PASS module=$module unresolved=$(wc -l < "$f.undefined.txt")"
done
# Require the genuine object references to actual Kodi, not a standalone shim.
grep -q ' U XBMCAddon::xbmcaddon::Addon::getAddonInfo' AddonModuleXbmcaddon.undefined.txt
grep -q ' U XBMCAddon::xbmc::log(' AddonModuleXbmc.undefined.txt
sha256sum ./*.i.xml ./*.i.cpp ./*.o > SHA256SUMS
printf '%s\n' 'KODI_BINDING_HOST_GENERATION_PASS linked=0 imported=0 kodi_runtime=0 target=host-linux'
