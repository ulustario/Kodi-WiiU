#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
[[ $# == 3 ]] || { echo "Uso: $0 LIBSMB2 ADDON OUT";exit 2; }
src="$(realpath "$1")";addon="$(realpath "$2")";mkdir -p "$3";out="$(realpath "$3")"
python3 -B "$root/source_audit.py" --lib "$src" --addon "$addon" | tee "$out/source-proof.txt"
flags=(-std=gnu11 -O2 -Wall -Wextra -DHAVE_STDINT_H -DHAVE_STDLIB_H -DHAVE_STRING_H
 -DHAVE_TIME_H -DHAVE_SYS_TIME_H -DSTDC_HEADERS -DHAVE_SYS_TYPES_H -DHAVE_SYS_SOCKET_H
 '-D_U_=__attribute__((unused))' '-D_R_(A,B)=__attribute__((format(printf,A,B)))'
 -I"$src/include" -I"$src/include/smb2" -I"$src/lib")
cc -std=gnu11 -Wall -Wextra -Werror -I"$src/include" -c "$root/api_contract.c" -o "$out/api-contract.o"
# Solo due test ufficiali offline; nessuno script test SMB, socket o server.
for t in utf8-unit timestamps-unit;do
 cc "${flags[@]}" "$src/tests/$t.c" -o "$out/$t"
 "$out/$t" | tee "$out/$t.log"
done
grep -Fx 'utf8-check checks=18 failures=0' "$out/utf8-unit.log"
grep -Fx 'timestamps-check checks=25 failures=0' "$out/timestamps-unit.log"
cc -std=c11 -O2 -Wall -Wextra -Werror "$root/seek_width.c" -o "$out/seek-width"
"$out/seek-width" | tee "$out/seek-width.log"
grep -Fx 'seek-width-check valid=4294967274 narrowed=-22 large=4294967328 failures=0' "$out/seek-width.log"
echo "KODI_SMB2_HOST_PURE_PASS (43 offline conversion checks + seek width model, no SMB connections)"
