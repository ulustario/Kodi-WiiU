#!/usr/bin/env bash
# Build nativa, nessun lancio o download automatico: usare checkout verificati.
set -euo pipefail
if [[ $# != 4 ]]; then
  echo "Uso: $0 KODI_ROOT GX2GL_ROOT CAFEGLSL_ROOT BUILD_DIR" >&2; exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
kodi="$(realpath "$1")"
gx="$(realpath "$2")"
cafe="$(realpath "$3")"
build="$(realpath -m "$4")"
: "${DEVKITPRO:?Impostare DEVKITPRO}"
: "${DEVKITPPC:?Impostare DEVKITPPC}"
export PATH="$DEVKITPPC/bin:$DEVKITPRO/portlibs/wiiu/bin:$DEVKITPRO/portlibs/ppc/bin:$PATH"
require_pin() {
  [[ "$(git -C "$1" rev-parse HEAD)" == "$2" ]] || { echo "Pin errato: $1" >&2; exit 1; }
  git -C "$1" diff --quiet HEAD -- || { echo "Sorgenti modificati: $1" >&2; exit 1; }
}
require_pin "$kodi" a3a448d26b8d560a65655dab2cd122994dc4e146
require_pin "$gx" 25fb14263e510e44e42ee523c5619dbfd0cd866e
require_pin "$cafe" fc444366ecf038914385e88dc2cc7903ef058a67
python3 "$root/provider_trace.py" "$cafe" "$gx" "$build/provider-trace.json"
bash "$root/build_cafeglsl.sh" "$cafe" "$build" "$root"
bash "$root/local-bundle/prepare.sh" "$kodi" "$build/local-bundle-work"
# Riusa il prefisso XML statico verificato dal keymap originale; nessun nuovo save.
export SETTINGS_CONTAINER_IMAGE="${GL_CONTAINER_IMAGE:-local-unverified}"
mkdir -p "$build/gui-image-proof/xml"
GITHUB_OUTPUT="$build/xml-output.txt" bash "$root/../kodi-settings-gate/build_xml_prefix.sh" wiiu "$kodi" "$build/gui-image-xml-work" "$root/../build/kodi-settings-xml-prefix" "$build/gui-image-proof/xml"
cmake -S "$root" -B "$build" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake" \
  -DCMAKE_BUILD_TYPE=Release \
  -DKODI_ROOT="$kodi" -DGX2GL_ROOT="$gx" -DGX2GL_CAFEGLSL_ROOT="$cafe"
bash "$root/local-bundle/host.sh" "$kodi" "$gx" "$build" | tee "$build/local-bundle-proof/host.log"
python3 -B "$root/local-bundle/oracle.py"
bash "$root/gui-manager-local/host.sh" "$kodi" "$gx" "$build" | tee "$build/gui-manager-proof/host.log"
python3 -B "$root/gui-manager-local/oracle.py"
bash "$root/gui-control-local/host.sh" "$kodi" "$gx" "$build" | tee "$build/gui-control-proof/host.log"
python3 -B "$root/gui-control-local/oracle.py"
bash "$root/gui-image-local/host.sh" "$kodi" "$gx" "$build" | tee "$build/gui-image-proof/host.log"
# Prova indipendente del corpo originale e del fix sulla memoria CPU;
# il test proiettato non pretende un CTexture/GL completo. Il RPX
# eserciterà separatamente il vero CGLTexture e i texel di padding.
python3 -B "$root/texture_edge_source.py" "$kodi" "$build/texture-edge-source"
for mode in original fixed;do
  "${CXX_FOR_BUILD:-g++}" -std=c++17 -O2 -Wall -Wextra -Werror \
    -I"$root/tests" -I"$build/texture-edge-source" \
    "$build/texture-edge-source/$mode.cpp" "$root/tests/texture_edge_host.cpp" \
    -o "$build/texture-edge-$mode"
  "$build/texture-edge-$mode" "$mode"
done | tee "$build/texture-edge-host.log"
python3 -B "$root/tests/texture_edge_oracle.py"
# Prova del ramo native CCriticalSection prima della compilazione.
printf '%s\n' '#include "threads/CriticalSection.h"' | \
  "$DEVKITPPC/bin/powerpc-eabi-g++" -mcpu=750 -meabi -mhard-float -D__WIIU__ -DTARGET_POSIX \
  -I"$build/graphic-context-source" -I"$DEVKITPRO/wut/include" -E -x c++ - | \
  grep -F 'class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CWiiURecursiveMutex>' > "$build/native-lock-preprocessor.txt"
# Gate host dello stesso TU staged, nessun emulatore o stub servizi.
"${CXX_FOR_BUILD:-g++}" -std=c++17 -O2 -Wall -Wextra -Werror \
  -DHAS_GL -DTARGET_WIIU -I"$build/matrix-source" -I"$gx/include" \
  "$build/matrix-source/rendering/MatrixGL.cpp" "$root/tests/matrix_host.cpp" \
  -o "$build/matrix-host-test"
"$build/matrix-host-test"
# Contesto originale e pthread reali anche su host.
"${CXX_FOR_BUILD:-g++}" -std=c++17 -O2 -Wall -Wextra -Werror -pthread -DTARGET_POSIX \
  -isystem "$build/graphic-context-source" \
  "$build/graphic-context-source/windowing/GraphicContext.cpp" \
  "$build/graphic-context-source/windowing/Resolution.cpp" \
  "$build/graphic-context-source/platform/posix/threads/RecursiveMutex.cpp" \
  "$root/tests/graphic_context_host.cpp" -o "$build/graphic-context-host-test"
"$build/graphic-context-host-test"
# Solo sintassi host del vero Shader.cpp contro gli header GL originali; FS è target.
"${CXX_FOR_BUILD:-g++}" -std=c++17 -Wall -Wextra -Werror -DHAS_GL -DTARGET_WIIU \
  -I"$build/shader-class-source" -I"$build/matrix-source" -I"$gx/include" -I"$root/source" \
  -fsyntax-only "$build/shader-class-source/guilib/Shader.cpp"
# Sintassi host del vero CGLShader e del confine reale: gli header Kodi
# non modificati sono di sistema come nel target GraphicContext.
"${CXX_FOR_BUILD:-g++}" -std=c++17 -Wall -Wextra -Werror -DHAS_GL -DTARGET_WIIU -DTARGET_POSIX \
  -I"$build/real-shader-source" -I"$build/shader-class-source" -I"$build/matrix-source" \
  -isystem "$build/graphic-context-source" -I"$gx/include" -I"$root/source" \
  -fsyntax-only "$build/real-shader-source/rendering/gl/GLShader.cpp" \
  "$root/source/real_shader_platform.cpp" "$root/source/real_shader_probe.cpp"
# Sintassi dei TU originali Texture e corpo DrawQuad sui veri header.
"${CXX_FOR_BUILD:-g++}" -std=c++17 -Wall -Wextra -Werror -DHAS_GL -DTARGET_WIIU -DTARGET_POSIX \
  -I"$build/texture-source" -I"$build/real-shader-source" -I"$build/shader-class-source" \
  -I"$build/matrix-source" -isystem "$build/graphic-context-source" -I"$gx/include" -I"$root/source" \
  -fsyntax-only "$build/texture-source/guilib/Texture.cpp" "$build/texture-source/guilib/TextureGL.cpp" \
  "$build/texture-source/platform/linux/MemUtils.cpp" "$build/texture-source/guilib/GUITextureGL.cpp" \
  "$build/texture-source/utils/GLUtils.cpp" "$root/source/texture_platform.cpp" "$root/source/texture_probe.cpp"
# Sintassi dei TU batch originali, array/map reali e selettori nativi.
"${CXX_FOR_BUILD:-g++}" -std=c++17 -Wall -Wextra -Werror -DHAS_GL -DTARGET_WIIU -DTARGET_POSIX -DKODI_GUI_BATCH_GATE \
  -I"$build/gui-batch-source" -I"$build/texture-source" -I"$build/real-shader-source" -I"$build/shader-class-source" \
  -I"$build/matrix-source" -isystem "$build/graphic-context-source" -I"$gx/include" -I"$root/source" \
  -fsyntax-only "$build/gui-batch-source/guilib/TextureManager.cpp" "$build/gui-batch-source/guilib/GUITexture.cpp" \
  "$build/gui-batch-source/guilib/GUITextureGL.cpp" "$build/gui-batch-source/windowing/GraphicContext.cpp" \
  "$root/source/gui_batch_probe.cpp" "$root/source/gui_render_probe.cpp"
# Il compilatore host esercita lo stesso ramo C originale selezionato dal target WUT.
"${CXX_FOR_BUILD:-g++}" -std=c++17 -O2 -Wall -Wextra -Werror -D__WIIU__ \
  -I"$build/gui-batch-source" "$root/tests/mathutils_wiiu_host.cpp" -o "$build/mathutils-wiiu-host-test"
"$build/mathutils-wiiu-host-test"
# Prova indipendente dal compilatore host: stesse opzioni PPC di WUT.
printf '%s\n' '#include "utils/MathUtils.h"' | \
  "$DEVKITPPC/bin/powerpc-eabi-g++" -mcpu=750 -meabi -mhard-float -D__WIIU__ \
  -I"$build/gui-batch-source" -dM -E -x c++ - | \
  grep -E '^#define (DISABLE_MATHUTILS_ASM_ROUND_INT|__WIIU__|__PPC__|__PPC|__powerpc__|__ppc__)([[:space:]]|$)' | \
  tee "$build/mathutils-ppc-preprocessor.txt"
grep -Eq '^#define DISABLE_MATHUTILS_ASM_ROUND_INT([[:space:]]|$)' "$build/mathutils-ppc-preprocessor.txt"
python3 -B "$root/tests/gui_render_oracle.py"
python3 -B "$root/tests/gui_render_hidden_oracle.py"
cmake --build "$build"
# Il risultato statico viene preparato per la cache solo dopo la build nativa riuscita.
if [[ -n "${KODI_CAFEGLSL_CACHE_DIR:-}" ]]; then
  python3 "$root/cafeglsl_cache.py" package "$KODI_CAFEGLSL_CACHE_DIR" "$KODI_CAFEGLSL_KEY_FILE" "$cafe/build-cafe/cafecompiler/libcafeglsl.a"
fi
