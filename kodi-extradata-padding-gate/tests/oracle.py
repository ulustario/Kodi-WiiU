#!/usr/bin/env python3
"""Oracolo indipendente dei due casi: 96x96 coppie, 96*95/2 shrink."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_EXTRADATA_PADDING_"
def expected(variant):
    stale=4560 if variant=="original" else 0
    return [PREFIX+f"MATRIX variant={variant} cases=9216 shrinks=4560 stale={stale} payload=9216 reuse=9216",
            PREFIX+f"SEQUENCE variant={variant} successive_shrink=95 growth_zero=1 payload=1",
            PREFIX+f"PASS variant={variant} rc=0"]
def classify(text,variant):
    got=[x for x in text.splitlines() if x.startswith(PREFIX)]
    return got==expected(variant),got
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("original",type=Path,nargs="?");p.add_argument("corrected",type=Path,nargs="?");a=p.parse_args()
    if a.self_test:
        for v in ("original","corrected"):
            lines=expected(v)
            assert classify("\n".join(lines),v)[0]
            assert not classify("\n".join(expected("corrected" if v=="original" else "original")),v)[0]
            for i in range(len(lines)):
                assert not classify("\n".join(lines[:i]+lines[i+1:]),v)[0]
                assert not classify("\n".join(lines[:i]+[lines[i]]+lines[i:]),v)[0]
        print(PREFIX+"ORACLE_SELF_TEST_PASS");return
    if not a.original or not a.corrected:p.error("log di entrambi i binari richiesti")
    for v,path in (("original",a.original),("corrected",a.corrected)):
        ok,got=classify(path.read_text(),v)
        if not ok:raise SystemExit("Oracolo padding non corrispondente: "+repr(got))
    print(PREFIX+"HOST_DIFFERENTIAL_PASS")
if __name__=="__main__":main()
