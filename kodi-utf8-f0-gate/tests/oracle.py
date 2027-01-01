#!/usr/bin/env python3
"""Oracolo indipendente Python decoder strict per matrice F0; non certifica tutto UTF8."""
import argparse
from pathlib import Path
def expected(original):
    accepted=fp=fn=0
    for second in range(0x80,0xc0):
        for third in range(0x80,0xc0):
            x=bytes((0xf0,second,third,0x80))
            try:x.decode("utf-8","strict");valid=True
            except UnicodeDecodeError:valid=False
            actual=(second<=0x9f and third>=0x90) if original else valid
            accepted+=actual;fp+=actual and not valid;fn+=valid and not actual
    name="original" if original else "corrected"
    return [
        f"KODI_WIIU_UTF8_F0_MATRIX variant={name} cases=4096 accepted={accepted} false_positive={fp} false_negative={fn}",
        f"KODI_WIIU_UTF8_F0_BOUNDARIES variant={name} emoji_valid={int(not original)} overlong_valid={int(original)} max_f0_valid={int(not original)} truncated_rejected=1 surrogate_rejected=1 too_high_rejected=1 min_f1_valid=1 max_scalar_valid=1",
        f"KODI_WIIU_UTF8_F0_PASS variant={name} rc=0"
    ]
def classify(text,original):
    return [x for x in text.splitlines() if x.startswith("KODI_WIIU_UTF8_F0_")]==expected(original)
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--variant",choices=["original","corrected"]);p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
    if a.self_test:
        for original in (True,False):
            e=expected(original);assert classify("\n".join(e),original)
            for i in range(len(e)):
                assert not classify("\n".join(e[:i]+e[i+1:]),original)
                assert not classify("\n".join(e[:i]+[e[i]]+e[i:]),original)
        print("KODI_WIIU_UTF8_F0_ORACLE_SELF_TEST_PASS");return
    if not a.log or not a.variant:p.error("log e variant richiesti")
    if not classify(a.log.read_text(),a.variant=="original"):raise SystemExit("Oracolo F0 non corrispondente")
    print("KODI_WIIU_UTF8_F0_HOST_ORACLE_PASS",a.variant)
if __name__=="__main__":main()
