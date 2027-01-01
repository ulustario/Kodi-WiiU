#!/usr/bin/env bash
set -euo pipefail
combined_root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
readback_root="$(cd "$combined_root/../cemu-readback-views-experiment" && pwd -P)"
sd_root="$(cd "$combined_root/../cemu-sd-experiment" && pwd -P)"
clear_root="$(cd "$readback_root/../cemu-clear-experiment" && pwd -P)"
root="$(cd "$clear_root/../cemu-patched" && pwd -P)"
[[ $# == 2 ]]
src="$1"
out="$2"
pin=a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98
[[ ! -e "$src" && ! -e "$out" ]]
mkdir -p "$src" "$out"
src="$(cd "$src" && pwd -P)"
out="$(cd "$out" && pwd -P)"
git -C "$src" init
git -C "$src" remote add origin https://github.com/cemu-project/Cemu.git
git -C "$src" fetch --depth=1 origin "$pin"
git -C "$src" checkout --detach FETCH_HEAD
[[ "$(git -C "$src" rev-parse HEAD)" == "$pin" ]]
# Non clonare vcpkg: Cemu supporta esplicitamente le librerie sistema.
# Gitlink upstream fissano le dipendenze rimanenti.
git -C "$src" submodule update --init --recursive --depth 1 \
    dependencies/ZArchive dependencies/cubeb dependencies/Vulkan-Headers dependencies/imgui
python3 -B "$root/apply_trap_patch.py" "$src" --check
python3 -B "$root/apply_trap_patch.py" "$src"
mapfile -t paths < <(git -C "$src" diff --name-only | sort)
[[ "${#paths[@]}" == 2 ]]
[[ "${paths[0]}" == src/Cafe/HW/Espresso/Interpreter/PPCInterpreterImpl.cpp ]]
[[ "${paths[1]}" == src/Cafe/HW/Espresso/Interpreter/PPCInterpreterOPC.hpp ]]
git -C "$src" diff --binary > "$out/Cemu-conditional-trap.patch"
python3 -B "$clear_root/apply_clear_patch.py" "$src" --check
python3 -B "$clear_root/apply_clear_patch.py" "$src"
python3 -B "$clear_root/check_clear_logic.py" "$src"
mapfile -t paths < <(git -C "$src" diff --name-only | sort)
[[ "${#paths[@]}" == 3 ]]
[[ "${paths[0]}" == src/Cafe/HW/Espresso/Interpreter/PPCInterpreterImpl.cpp ]]
[[ "${paths[1]}" == src/Cafe/HW/Espresso/Interpreter/PPCInterpreterOPC.hpp ]]
[[ "${paths[2]}" == src/Cafe/HW/Latte/Core/LatteRenderTarget.cpp ]]
python3 -B "$readback_root/apply_readback_views_patch.py" "$src" --check
python3 -B "$readback_root/apply_readback_views_patch.py" "$src"
python3 -B "$readback_root/check_readback_views_logic.py" "$src"
mapfile -t paths < <(git -C "$src" diff --name-only | sort)
[[ "${#paths[@]}" == 4 ]]
[[ "${paths[0]}" == src/Cafe/HW/Espresso/Interpreter/PPCInterpreterImpl.cpp ]]
[[ "${paths[1]}" == src/Cafe/HW/Espresso/Interpreter/PPCInterpreterOPC.hpp ]]
[[ "${paths[2]}" == src/Cafe/HW/Latte/Core/LatteRenderTarget.cpp ]]
[[ "${paths[3]}" == src/Cafe/OS/libs/gx2/GX2_Surface_Copy.cpp ]]
mkdir -p "$out/build-inputs"
cp "$src/src/Cafe/OS/libs/coreinit/coreinit_FS.cpp" "$out/build-inputs/coreinit_FS.original.cpp"
python3 -B "$sd_root/apply_fs_patch.py" "$src" --check
python3 -B "$sd_root/apply_fs_patch.py" "$src"
mapfile -t paths < <(git -C "$src" diff --name-only | sort)
[[ "${#paths[@]}" == 5 ]]
[[ "${paths[0]}" == src/Cafe/HW/Espresso/Interpreter/PPCInterpreterImpl.cpp ]]
[[ "${paths[1]}" == src/Cafe/HW/Espresso/Interpreter/PPCInterpreterOPC.hpp ]]
[[ "${paths[2]}" == src/Cafe/HW/Latte/Core/LatteRenderTarget.cpp ]]
[[ "${paths[3]}" == src/Cafe/OS/libs/coreinit/coreinit_FS.cpp ]]
[[ "${paths[4]}" == src/Cafe/OS/libs/gx2/GX2_Surface_Copy.cpp ]]
# Eseguibile non-debug, senza LTO Release che pesa molto sul runner;
# configurazione diagnostica dichiarata, non benchmark né release ufficiale.
pkg-config --print-errors --modversion hidapi-hidraw
cmake -S "$src" -B "$src/build" -G Ninja -DCMAKE_BUILD_TYPE=MinSizeRel \
    -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ \
    -DCMAKE_MODULE_PATH="$root/cmake" \
    -DCMAKE_EXE_LINKER_FLAGS_INIT="-fuse-ld=lld" \
    -DENABLE_VCPKG=OFF -DENABLE_WAYLAND=OFF -DENABLE_FERAL_GAMEMODE=OFF \
    -DENABLE_DISCORD_RPC=OFF -DEMULATOR_VERSION_MAJOR=2 -DEMULATOR_VERSION_MINOR=6
cmake --build "$src/build" --target CemuBin --parallel "$(nproc)"
test -x "$src/bin/Cemu_minsizerel"
cp "$src/bin/Cemu_minsizerel" "$out/Cemu"
cp "$src/LICENSE.txt" "$out/LICENSE.Cemu.txt"
# Risorse proprie pubbliche Cemu, non asset di giochi o firmware.
cp -a "$src/bin/resources" "$out/resources"
if [[ -d "$src/bin/gameProfiles/default" ]]; then
    mkdir "$out/gameProfiles"
    cp -a "$src/bin/gameProfiles/default" "$out/gameProfiles/default"
fi
{
    echo "source=$pin"
    echo "patch_sha256=$(sha256sum "$root/apply_trap_patch.py" | cut -d' ' -f1)"
    echo "clear_patch_sha256=$(sha256sum "$clear_root/apply_clear_patch.py" | cut -d' ' -f1)"
    echo "clear_original_blob=2efef5bfffcd7e10d886cb8919a697a37ef9cde7"
    echo "clear_logic_sha256=$(sha256sum "$clear_root/check_clear_logic.py" | cut -d' ' -f1)"
    echo "readback_patch_sha256=$(sha256sum "$readback_root/apply_readback_views_patch.py" | cut -d' ' -f1)"
    echo "readback_original_blob=fe785d612c32c5a4b02bdc28a5cdc9f2e3d09e55"
    echo "readback_logic_sha256=$(sha256sum "$readback_root/check_readback_views_logic.py" | cut -d' ' -f1)"
    echo "fs_original_blob=0fc8912f290518c83a9514b4748a73071d36c40c"
    echo "fs_original_sha=0a93e7268e05957233adec482801ff9fde7ca8de785cc34f76bf730d0eb1e815"
    echo "fs_patched_sha=3f3a9cfbbe1dd818a18ef74f60f11b3ecd42c8e64348bb597d617268b78c1f1f"
    echo "fs_patch_sha256=$(sha256sum "$sd_root/sd-fsunmount.patch" | cut -d' ' -f1)"
    echo "fs_applier_sha256=$(sha256sum "$sd_root/apply_fs_patch.py" | cut -d' ' -f1)"
    echo "hidapi_find_module_sha256=$(sha256sum "$root/cmake/Findhidapi.cmake" | cut -d' ' -f1)"
    echo "glslang_find_module_sha256=$(sha256sum "$root/cmake/Findglslang.cmake" | cut -d' ' -f1)"
    echo "build_type=MinSizeRel"
    echo "build_options=ENABLE_VCPKG=OFF ENABLE_WAYLAND=OFF ENABLE_FERAL_GAMEMODE=OFF ENABLE_DISCORD_RPC=OFF"
    echo "host_platform=$(uname -m)"
    echo "runner_image=${ImageOS:-local} ${ImageVersion:-unknown}"
    git -C "$src" submodule status --recursive
    for path in "${paths[@]}"; do printf '%s %s\n' "$(git -C "$src" hash-object "$path")" "$path"; done
    clang++ --version
    cmake --version
} > "$out/BUILD-PROOF.txt"
git -C "$src" diff --binary -- src/Cafe/HW/Latte/Core/LatteRenderTarget.cpp > "$out/Cemu-linear-clear-readback.patch"
git -C "$src" diff --binary -- src/Cafe/OS/libs/gx2/GX2_Surface_Copy.cpp > "$out/Cemu-aligned-views-staging-readback.patch"
git -C "$src" diff --binary -- src/Cafe/OS/libs/coreinit/coreinit_FS.cpp > "$out/Cemu-sd-unmount.patch"
mkdir -p "$out/build-inputs"
cp "$sd_root/apply_fs_patch.py" "$sd_root/sd-fsunmount.patch" "$out/build-inputs/"
cp "$root/cmake/Findhidapi.cmake" "$root/cmake/Findglslang.cmake" "$out/build-inputs/"
cp "$clear_root/apply_clear_patch.py" "$clear_root/check_clear_logic.py" "$out/build-inputs/"
cp "$readback_root/apply_readback_views_patch.py" "$readback_root/check_readback_views_logic.py" "$out/build-inputs/"
dpkg-query -W > "$out/dpkg-inventory.txt"
ldd "$out/Cemu" > "$out/ldd-build.txt"
! grep -q 'not found' "$out/ldd-build.txt"
test "$(du -sb "$out" | cut -f1)" -lt 157286400
(cd "$out" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
python3 -B "$combined_root/verify_combined_package.py" "$out"
echo 'CEMU_COMBINED_SD_VIEWS_BUILD_COMPLETE (guest execution pending)'
