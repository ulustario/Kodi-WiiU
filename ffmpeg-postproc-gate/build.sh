#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
if [[ $# != 3 ]]; then
    echo "Uso: bash ffmpeg-postproc-gate/build.sh <work-dir> <prefix-dir> <artifact-dir>" >&2
    exit 2
fi
mkdir -p "$1" "$3"
work="$(cd "$1" && pwd -P)"
prefix="$(realpath -m "$2")"
out="$(cd "$3" && pwd -P)"
: "${DEVKITPRO:?DEVKITPRO non definito}"
: "${DEVKITPPC:?DEVKITPPC non definito}"
[[ "$prefix" == "$repo/build/ffmpeg-postproc-prefix" && "$work" != "$prefix" && "$out" != "$prefix" ]] || {
    echo "Prefix cache deve essere la directory dedicata build/ffmpeg-postproc-prefix" >&2
    exit 2
}
if [[ "${GITHUB_ACTIONS:-}" == true ]]; then
    [[ "$(cd "${GITHUB_WORKSPACE:?}" && pwd -P)" == "$repo" ]]
fi
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
tar_sha=945e34840092dc0fd3824eb1af2be79868af2afb4fe13159b19a9bcfc464cc4d53243c13ff065199290e9393ddbf4b1c5c8abccf83a31a31d6c7490e499fd1fc
url=https://mirrors.kodi.tv/build-deps/sources/ffmpeg-6.0.1.tar.gz
tool="$DEVKITPPC/bin/powerpc-eabi-"
[[ "$("${tool}gcc" -dumpmachine)" == powerpc-eabi ]] || { echo "Compiler target non PPC"; exit 1; }
identity="$work/identity.txt"
{
    printf 'source_tar_sha512=%s\n' "$tar_sha"
    printf 'declared_container=%s\n' "${FFMPEG_CONTAINER_IMAGE:-local-unverified}"
    printf 'install_prefix=%s\n' "$prefix"
    "${tool}gcc" -dumpmachine
    "${tool}gcc" --version
    dkp-pacman -Q devkitPPC wut wut-tools wiiu-cmake devkitppc-newlib
    sha256sum "$root/build.sh" "${tool}gcc" "${tool}ar" "${tool}ld" \
      "$DEVKITPRO/cmake/WiiU.cmake" "$DEVKITPRO/wut/share/wut.specs" "$DEVKITPRO/wut/share/wut.ld"
} > "$identity"
cp "$identity" "$out/ffmpeg-identity.txt"
printf '%s\n' "$head" > "$out/source-commit.txt"

require_define() {
    local file="$1" key="$2" value="$3"
    if ! grep -Fxq "#define $key $value" "$file"; then
        printf 'FF6 config mismatch: %s expected %s=%s\n' "$(basename "$file")" "$key" "$value" >&2
        grep -E "^#define $key " "$file" >&2 || true
        return 1
    fi
}

validate_prefix() {
    [[ -s "$prefix/lib/libpostproc.a" && -s "$prefix/lib/libavutil.a" &&
       -s "$prefix/include/libpostproc/postprocess.h" && -s "$prefix/include/libavutil/avutil.h" &&
       -s "$prefix/metadata/installed.sha256" && -s "$prefix/metadata/COPYING.GPLv2" ]] || return 1
    # Non accettare decoder/filtri o altre librerie nel prefix GPL isolato.
    for lib in avcodec avformat avfilter swscale swresample avdevice; do
        [[ ! -e "$prefix/lib/lib${lib}.a" ]] || return 1
    done
    cmp -s "$identity" "$prefix/metadata/identity.txt" || return 1
    (cd "$prefix" && find include lib metadata -type f ! -path metadata/installed.sha256 -print0 | \
         LC_ALL=C sort -z | xargs -0 sha256sum) > "$work/actual-installed.sha256" || return 1
    cmp -s "$work/actual-installed.sha256" "$prefix/metadata/installed.sha256" || return 1
    # FFmpeg6 configure: enabled asm || { arch=c; disable $ARCH_LIST $ARCH_EXT_LIST; }
    # Il gate sceglie C generico (ARCH_PPC=0), ma il *compiler* ed ogni
    # singolo oggetto archivio devono essere reali PPC32 big endian.
    require_define "$prefix/metadata/config.h" ARCH_PPC 0 || return 1
    require_define "$prefix/metadata/config.h" HAVE_BIGENDIAN 1 || return 1
    require_define "$prefix/metadata/config.h" HAVE_ALTIVEC 0 || return 1
    require_define "$prefix/metadata/config.h" HAVE_VSX 0 || return 1
    require_define "$prefix/metadata/config.h" CONFIG_GPL 1 || return 1
    require_define "$prefix/metadata/config.h" CONFIG_NONFREE 0 || return 1
    require_define "$prefix/metadata/config.h" CONFIG_POSTPROC 1 || return 1
    require_define "$prefix/metadata/config.h" CONFIG_AVUTIL 1 || return 1
    require_define "$prefix/metadata/config.h" CONFIG_NETWORK 0 || return 1
    for lib in AVCODEC AVFORMAT AVFILTER SWSCALE SWRESAMPLE AVDEVICE; do
        require_define "$prefix/metadata/config.h" "CONFIG_${lib}" 0 || return 1
    done
    if grep -Eq "^#define CONFIG_[A-Z0-9_]+_PROTOCOL 1$" "$prefix/metadata/config_components.h"; then
        echo "Protocollo inatteso nel gate postproc" >&2; return 1
    fi
    # Inventario di tutti gli oggetti statici, non un singolo header.
    "${tool}readelf" -h "$prefix/lib/libpostproc.a" "$prefix/lib/libavutil.a" > "$out/target-archive-headers.txt" || return 1
    awk '/Class:/{n++; if($0 !~ /ELF32/)bad=1}
         /Data:/{if($0 !~ /big endian/)bad=1}
         /Machine:/{if($0 !~ /PowerPC/)bad=1}
         END{exit(n==0||bad)}' "$out/target-archive-headers.txt"
}

if validate_prefix; then
    echo "KODI_WIIU_POSTPROC_LIBRARY_CACHE_VALID"
else
    # Sposta solo il prefix dedicato, non cancellare cache/checkout estranei.
    if [[ -e "$prefix" ]]; then
        rejected="$(mktemp -d "$work/rejected-prefix.XXXXXX")"
        mv "$prefix" "$rejected/prefix"
    fi
    mkdir -p "$prefix"
    tmp="$(mktemp -d "$work/ffmpeg6.XXXXXX")"
    mkdir "$tmp/source" "$tmp/build"
    trap 'if [[ -f "$tmp/build/ffbuild/config.log" ]]; then cp "$tmp/build/ffbuild/config.log" "$out/ffmpeg-config.log"; fi' EXIT
    curl --fail --location --retry 2 --proto '=https' --proto-redir '=https' "$url" -o "$tmp/ffmpeg.tar.gz"
    printf '%s  %s\n' "$tar_sha" "$tmp/ffmpeg.tar.gz" | sha512sum -c -
    tar -xzf "$tmp/ffmpeg.tar.gz" --strip-components=1 -C "$tmp/source"
    (
        cd "$tmp/build"
        "$tmp/source/configure" \
            --prefix="$prefix" --enable-cross-compile --arch=ppc --cpu=750 --target-os=none \
            --cross-prefix="$tool" --pkg-config="$DEVKITPRO/portlibs/wiiu/bin/powerpc-eabi-pkg-config" \
            --extra-cflags="-meabi -mhard-float -D__WIIU__ -I$DEVKITPRO/wut/include" \
            --extra-ldflags="-L$DEVKITPRO/wut/lib -L$DEVKITPRO/portlibs/wiiu/lib -L$DEVKITPRO/portlibs/ppc/lib -specs=$DEVKITPRO/wut/share/wut.specs" \
            --extra-libs="-lwut -lm" \
            --enable-static --disable-shared --disable-nonfree --disable-version3 \
            --disable-autodetect --disable-network --disable-programs --disable-doc --disable-debug \
            --disable-runtime-cpudetect --disable-asm --disable-altivec --disable-vsx --disable-power8 \
            --disable-pthreads --disable-w32threads --disable-os2threads \
            --disable-bzlib --disable-lzma --disable-iconv --disable-zlib \
            --disable-all --enable-avutil --enable-postproc --enable-gpl --disable-protocols
        make -j"$(nproc)"
        make install
    )
    mkdir -p "$prefix/metadata"
    cp "$identity" "$prefix/metadata/identity.txt"
    cp "$tmp/build/config.h" "$tmp/build/config_components.h" "$prefix/metadata/"
    cp "$tmp/source/"{COPYING.GPLv2,COPYING.LGPLv2.1} "$prefix/metadata/"
    (cd "$prefix" && find include lib metadata -type f ! -path metadata/installed.sha256 -print0 | \
        LC_ALL=C sort -z | xargs -0 sha256sum) > "$prefix/metadata/installed.sha256"
    # Conservare configurazione e hash anche se una verifica successiva fallisce.
    cp "$prefix/metadata/"{config.h,config_components.h,COPYING.GPLv2,COPYING.LGPLv2.1,installed.sha256} "$out/"
    validate_prefix || { echo "Target prefix non valido" >&2; exit 1; }
    echo "KODI_WIIU_POSTPROC_LIBRARY_BUILD_VALID"
fi
# Verifica nuovamente senza condizionale e prima del link.
validate_prefix
cp "$prefix/metadata/"{config.h,config_components.h,COPYING.GPLv2,COPYING.LGPLv2.1,installed.sha256} "$out/"
# Compilare e creare RPX con il medesimo WUT del Gate0.
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release \
     -DFFMPEG_PREFIX="$prefix" -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 3 ]]
python3 "$repo/gate0/verify_artifacts.py" "${output_files[0]}" "${output_files[1]}" "${output_files[2]}" | tee "$out/format-report.txt"
cp "${output_files[1]}" "$out/kodi-wiiu-ffmpeg-postproc-gate.rpx"
cp "${output_files[2]}" "$out/kodi-wiiu-ffmpeg-postproc-gate.wuhb"
cp "$work/gate/ffmpeg-postproc-gate.map" "$out/"
"${tool}nm" "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in pp_get_context pp_get_mode_by_name_and_quality pp_postprocess pp_free_context pp_free_mode postproc_license postproc_version; do
    grep -Eq "[[:space:]]T $symbol$" "$out/linked-symbols.txt"
done
(cd "$out" && sha256sum kodi-wiiu-ffmpeg-postproc-gate.rpx kodi-wiiu-ffmpeg-postproc-gate.wuhb > SHA256SUMS)
# Limite conservativo cache: solo prefix verificato, mai build/source/fixture.
size_kib="$(du -sk "$prefix" | cut -f1)"
echo "KODI_WIIU_POSTPROC_PREFIX_KIB=$size_kib"
if (( size_kib <= 131072 )); then
    echo "KODI_WIIU_POSTPROC_CACHE_SAVE_ELIGIBLE"
    if [[ -n "${GITHUB_OUTPUT:-}" ]]; then printf 'cache_eligible=true\n' >> "$GITHUB_OUTPUT"; fi
fi
echo "KODI_WIIU_POSTPROC_BUILD_PASS (native execution not tested)"
