#!/usr/bin/env bash
# Build e cache del solo archivio statico CafeGLSL fissato.
set -euo pipefail
if [[ $# != 3 ]]; then echo "Uso: $0 CAFE BUILD ROOT" >&2; exit 2; fi
cafe="$1"
build="$2"
root="$3"
archive="$cafe/build-cafe/cafecompiler/libcafeglsl.a"
cache="${KODI_CAFEGLSL_CACHE_DIR:-}"
if [[ -n "$cache" ]]; then
  : "${KODI_CAFEGLSL_KEY_FILE:?Missing exact cache key proof}"
  # Valida il key file e la patch reale anche quando la cache manca.
  python3 "$root/cafeglsl_cache.py" validate-key "$cafe" "$root" "$KODI_CAFEGLSL_KEY_FILE" "$build/provider-trace.json"
  if python3 "$root/cafeglsl_cache.py" restore "$cache" "$KODI_CAFEGLSL_KEY_FILE" "$archive"; then
    exit 0
  fi
fi
(
  cd "$cafe"
  # La cache non può appartenere a un altro compiler/pin/configurazione.
  fingerprint="$(printf '%s\n' "$(git rev-parse HEAD)" "$(powerpc-eabi-gcc --version)" "$(meson --version)" 'cafe-wiiu-static-r600-release-v2-provider-trace' "$(sha256sum "$build/provider-trace.json" | cut -d' ' -f1)" | sha256sum | cut -d' ' -f1)"
  if [[ -f build-cafe/build.ninja ]]; then
    [[ -f build-cafe/kodi-build-fingerprint && "$(cat build-cafe/kodi-build-fingerprint)" == "$fingerprint" ]] || {
      echo "build-cafe preesistente con provenance non verificabile: usare checkout pulito" >&2; exit 1;
    }
  else
    bash cafecompiler/meson-cross.sh wiiu ppccross-ci build-cafe \
      -Dtools= -Dgallium-drivers=r600 -Dvulkan-drivers= \
      -Dglx=disabled -Degl=disabled -Dplatforms= -Dllvm=disabled \
      -Db_sanitize=none -Db_lundef=false -Db_staticpic=false -Db_lto=false \
      --buildtype=release
    printf '%s\n' "$fingerprint" > build-cafe/kodi-build-fingerprint
  fi
  ninja -j "${CMAKE_BUILD_PARALLEL_LEVEL:-2}" -C build-cafe cafecompiler/libcafeglsl.a
)
