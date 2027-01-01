#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd -P)"
[[ $# == 3 ]]
src="$(cd "$1" && pwd -P)"
mkdir -p "$2" "$3"
work="$(cd "$2" && pwd -P)";out="$(cd "$3" && pwd -P)"
python3 -B "$root/stage_utf8.py" "$src" "$work/staged"
cp "$work/staged/utf8-f0-source-proof.txt" "$out/"
python3 -B "$root/tests/oracle.py" --self-test
for variant in original corrected;do
 args=()
 if [[ "$variant" == original ]];then args=(-DUTF8_ORIGINAL);fi
 g++ -std=c++17 -O2 -Wall -Wextra -Werror -I"$src/xbmc" -I"$src/xbmc/utils" "${args[@]}" \
   "$work/staged/Utf8Utils-$variant.cpp" "$root/source/main.cpp" -o "$work/f0-$variant"
 "$work/f0-$variant" | tee "$out/$variant.log"
 python3 -B "$root/tests/oracle.py" --variant "$variant" "$out/$variant.log"
done
