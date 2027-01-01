#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd "$root/.." && pwd -P)"
[[ $# == 2 ]]
mkdir -p "$1" "$2"
work="$(cd "$1" && pwd -P)"
out="$(cd "$2" && pwd -P)"
: "${DEVKITPRO:?}" "${DEVKITPPC:?}"
head="$(git -c safe.directory="$repo" -C "$repo" rev-parse HEAD)"
[[ "${GITHUB_ACTIONS:-}" != true || "$head" == "${GITHUB_SHA:?}" ]]
dkp-pacman -Q wut > "$out/wut-version.txt"
cmake -S "$root" -B "$work/gate" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$DEVKITPRO/cmake/WiiU.cmake"
cmake --build "$work/gate" --parallel "$(nproc)"
mapfile -t output_files < "$work/gate/gate-files.txt"
[[ "${#output_files[@]}" -eq 2 ]]
"$DEVKITPPC/bin/powerpc-eabi-readelf" -h "${output_files[0]}" | tee "$out/target-elf.txt"
grep -F 'big endian' "$out/target-elf.txt"
grep -F 'PowerPC' "$out/target-elf.txt"
"$DEVKITPPC/bin/powerpc-eabi-nm" -C "${output_files[0]}" > "$out/linked-symbols.txt"
for symbol in KodiPacketPredicateExact KodiDurationPredicateExact KodiDurationPredicateWithCR KodiDurationPredicateUncertain KodiDurationPredicateUncertainWithCR; do
    grep -Eq "[[:space:]]${symbol}$" "$out/linked-symbols.txt"
done
cp "${output_files[1]}" "$out/cemu-packet-predicate-gate.rpx"
cp "$work/gate/cemu-packet-predicate-gate.map" "$out/"
printf '%s\n' "$head" > "$out/source-commit.txt"
(cd "$out" && sha256sum cemu-packet-predicate-gate.rpx > SHA256SUMS)
"$DEVKITPPC/bin/powerpc-eabi-objdump" -d --disassemble=KodiPacketPredicateExact "${output_files[0]}" > "$out/packet-predicate-disassembly.txt"
"$DEVKITPPC/bin/powerpc-eabi-objdump" -d --disassemble=KodiDurationPredicateExact "${output_files[0]}" > "$out/duration-predicate-disassembly.txt"
"$DEVKITPPC/bin/powerpc-eabi-objdump" -d --disassemble=KodiDurationPredicateWithCR "${output_files[0]}" > "$out/duration-trace-disassembly.txt"
grep -F '<KodiPacketPredicateExact>:' "$out/packet-predicate-disassembly.txt"
grep -F '<KodiDurationPredicateExact>:' "$out/duration-predicate-disassembly.txt"
grep -F '<KodiDurationPredicateWithCR>:' "$out/duration-trace-disassembly.txt"
"$DEVKITPPC/bin/powerpc-eabi-objdump" -d --disassemble=KodiDurationPredicateUncertain "${output_files[0]}" > "$out/duration-uncertain-disassembly.txt"
"$DEVKITPPC/bin/powerpc-eabi-objdump" -d --disassemble=KodiDurationPredicateUncertainWithCR "${output_files[0]}" > "$out/duration-uncertain-trace-disassembly.txt"
grep -F '<KodiDurationPredicateUncertain>:' "$out/duration-uncertain-disassembly.txt"
grep -F '<KodiDurationPredicateUncertainWithCR>:' "$out/duration-uncertain-trace-disassembly.txt"
echo "CEMU_PACKET_PREDICATE_BUILD_PASS (native execution not tested)"
