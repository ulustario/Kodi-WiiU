#!/usr/bin/env python3
"""Independent pinned fixture and playback callback lifetime oracle."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_LOCAL_PLAYBACK_"
EXPECTED=[
PREFIX+"FRAME index=0 pts_us=0 crc=2f363f3a/3d5fa1e3/22439648 matrix_bt601=1 pixels=4608",
PREFIX+"FRAME index=1 pts_us=40000 crc=102573f0/d316c2e2/b144c407 matrix_bt601=1 pixels=4608",
PREFIX+"FRAME index=2 pts_us=80000 crc=fb49a407/62e49376/362b0468 matrix_bt601=1 pixels=4608",
PREFIX+"FRAME index=3 pts_us=120000 crc=4928363f/8fd948ca/a74cff5f matrix_bt601=1 pixels=4608",
PREFIX+"FRAME index=4 pts_us=160000 crc=bfa067d9/174a3cb5/066219e4 matrix_bt601=1 pixels=4608",
PREFIX+"FRAME index=5 pts_us=200000 crc=84612307/76e5c85b/68aec7e2 matrix_bt601=1 pixels=4608",
PREFIX+"FRAME index=6 pts_us=240000 crc=8b721252/e7d1e699/dc83a9bf matrix_bt601=1 pixels=4608",
PREFIX+"FRAME index=7 pts_us=280000 crc=db0b7f3d/2ab1dd0e/790bfd51 matrix_bt601=1 pixels=4608",
PREFIX+"COMPLETE decoded=8 callback_presented=8 original_buffer_reuse=6 held_after_close=1 pool_released=1",
PREFIX+"STOP decoded=8 callback_presented=3 no_further_callback=1 drained=1 pool_released=1",
PREFIX+"INVALID null_presenter_rejected=1 no_decode=1",
PREFIX+"PASS rc=0 (bounded software local fixture)"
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
    if not a.log:p.error("log richiesto")
    if not classify(a.log.read_text())[0]:raise SystemExit("Oracolo playback non corrispondente")
if __name__=="__main__":main()
