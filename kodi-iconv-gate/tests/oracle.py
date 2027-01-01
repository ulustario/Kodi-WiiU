#!/usr/bin/env python3
"""Oracolo libiconv 1.17, solo API di conversione esplicita."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_ICONV_"
EXPECTED=[
PREFIX+"VERSION value=1.17 exact=1",
PREFIX+"ENDIAN utf16be=1 utf16le=1 ucs4be=1 ucs4le=1 roundtrip=1 scalar=1f3ae",
PREFIX+"LEGACY cp1252=1 euro=1 accent=1 roundtrip=1",
PREFIX+"ERRORS unknown_rejected=1 overlong_eilseq=1 truncated_einval=1 e2big_retry=1",
PREFIX+"PASS rc=0 (actual libiconv core)"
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
    if not ok:raise SystemExit("Oracolo iconv non corrispondente: "+repr(got))
    print(PREFIX+"HOST_ORACLE_PASS")
if __name__=="__main__":main()
