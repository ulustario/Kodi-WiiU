#!/usr/bin/env python3
"""Oracolo metodi statici originali CCharsetConverter, diagnostica delle divergenze."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_CHARSET_STATIC_"
EXPECTED=[
PREFIX+"LEGACY cp1252=1 roundtrip=1 empty=1 embedded_nul=1",
PREFIX+"UTF16 be=1 le=1 lenient_valid=1 original_strict_byte_terminator_rejected=1",
PREFIX+"WIDE utf16_typed=1 ucs4_typed=1 original_byte_output_extra_nul=1",
PREFIX+"NEGATIVE original_utf8_fast_path_unvalidated=1 alias_strict_rejected=1 alias_lenient_skipped=1 unsupported_alias_rejected=1",
PREFIX+"PASS rc=0 (original bounded static conversion)"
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
