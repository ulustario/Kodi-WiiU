#!/usr/bin/env python3
"""Oracolo metodi XML originali CCharsetDetection, diagnostica delle divergenze."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_CHARSET_DETECT_"
EXPECTED=[
PREFIX+"BOM utf8=1 utf16be_le=1 utf32be_le=1 gb18030=1 precedence=1",
PREFIX+"DECL ascii_case=1 utf8=1 utf7=1 wrong_multibyte_rejected=1 no_decl=1 short=1 not_first=1",
PREFIX+"WIDE utf16be=1 utf16le_wrong_decl=1 utf16_conflict=1 utf32le=1 ucs4be_wrong_decl=1",
PREFIX+"ORIGINAL ebcdic=1 equal_decl_returns_empty=1 utf7_signature_false_negative=1 utf7_wrong_offset_false_positive=1",
PREFIX+"PASS rc=0 (bounded original XML detection)"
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
