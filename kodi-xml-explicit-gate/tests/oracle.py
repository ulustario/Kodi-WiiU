#!/usr/bin/env python3
"""Oracolo ramo pubblico esplicito originale CXBMCTinyXML::Parse, diagnostica delle divergenze."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_XML_EXPLICIT_"
EXPECTED=[
PREFIX+"UTF8 suggested_uppercase=1 suggested_cleared=1 used_utf8=1 entity_repair=1",
PREFIX+"LEGACY ascii=1 suggested_cleared=1 used_empty=1",
PREFIX+"ORIGINAL exact_end_false_no_error=1 root_present=1 malformed_false_error=1 state_updated=1",
PREFIX+"BOUNDARY unknown_rejected=1 no_fallback=1 fresh_state_preserved=1 prior_state_preserved=1",
PREFIX+"PASS rc=0 (bounded original explicit XML Parse)"
]
def classify(text):
    got=[x for x in text.splitlines() if x.startswith(PREFIX)]
    return got==EXPECTED,got
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
    if a.self_test:
        assert classify("\n".join(EXPECTED))[0]
        for i in range(len(EXPECTED)):
            assert not classify("\n".join(EXPECTED[:i]+EXPECTED[i+1:]))[0]
            assert not classify("\n".join(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))[0]
        print(PREFIX+"ORACLE_SELF_TEST_PASS");return
    if not a.log:p.error("log host richiesto")
    ok,got=classify(a.log.read_text())
    if not ok:raise SystemExit("Oracolo charset static non corrispondente: "+repr(got))
    print(PREFIX+"HOST_ORACLE_PASS")
if __name__=="__main__":main()
