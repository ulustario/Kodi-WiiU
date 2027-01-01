#!/usr/bin/env python3
"""Oracolo host: PCRE 8.45 esatto, Unicode e riparazione XML originale."""
import argparse
import re
from pathlib import Path
PREFIX="KODI_WIIU_PCRE_"
ERROR="error<general>:PCRE: Called before compilation"
EXPECTED=[
PREFIX+"CONFIG version=8.45 utf8=1 unicode=1 jit=0",
PREFIX+"ASCII match=3 bytes=6 captures=2 named=1 replacement=1 no_match=1",
PREFIX+"UNICODE property=1 byte_offset=2 byte_length=2",
PREFIX+"UTF8 ascii=1 widths=1,2,3,4 overlong_rejected=1 truncated_rejected=1 resync=1",
PREFIX+"UTF8_ORIGINAL_DIVERGENCE f0_valid_rejected=1 f0_overlong_accepted=1",
ERROR,
PREFIX+"NEGATIVE uncompiled_rejected=1",
PREFIX+"XML original_entity_repair=1 valid_entities=1 bare_amp=1 unknown_entity=1 malformed_rejected=1 explicit_utf8=1 exact_end_false_no_error=1 trailing_ws_true=1",
PREFIX+"PASS rc=0 (original regex UTF8 and XML entity repair)"
]
LOG=re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3} T:\s*\d+\s+([A-Za-z]+) <([^>]+)>: (.*)$")
def classify(text):
    got=[]
    for line in text.splitlines():
        if line.startswith(PREFIX):got.append(line)
        else:
            m=LOG.fullmatch(line)
            if m and m.group(1).lower() in ("error","critical","fatal"):got.append(m.group(1).lower()+"<"+m.group(2)+">:"+m.group(3))
    return got==EXPECTED,got
def self_test():
    def raw(x):return "2027-01-01 00:00:00.001 T:12 ERROR <general>: PCRE: Called before compilation" if x==ERROR else x
    def log(lines):return "\n".join(raw(x) for x in lines)
    assert classify(log(EXPECTED))[0]
    for i in range(len(EXPECTED)):
        assert not classify(log(EXPECTED[:i]+EXPECTED[i+1:]))[0]
        assert not classify(log(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))[0]
    print(PREFIX+"ORACLE_SELF_TEST_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
    if a.self_test:self_test();return
    if not a.log:p.error("log host richiesto")
    ok,got=classify(a.log.read_text(errors="replace"))
    if not ok:raise SystemExit("Oracolo regex non corrispondente: "+repr(got))
    print(PREFIX+"HOST_ORACLE_PASS")
if __name__=="__main__":main()
