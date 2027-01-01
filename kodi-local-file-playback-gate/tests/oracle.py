#!/usr/bin/env python3
"""Actual file source, decoded fixture, ownership, strict failures and recovery."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_LOCAL_FILE_"
EXPECTED=[
PREFIX+"FRAME index=0 pts_us=0 crc=2f363f3a/3d5fa1e3/22439648 matrix=1",
PREFIX+"FRAME index=1 pts_us=40000 crc=102573f0/d316c2e2/b144c407 matrix=1",
PREFIX+"FRAME index=2 pts_us=80000 crc=fb49a407/62e49376/362b0468 matrix=1",
PREFIX+"FRAME index=3 pts_us=120000 crc=4928363f/8fd948ca/a74cff5f matrix=1",
PREFIX+"FRAME index=4 pts_us=160000 crc=bfa067d9/174a3cb5/066219e4 matrix=1",
PREFIX+"FRAME index=5 pts_us=200000 crc=84612307/76e5c85b/68aec7e2 matrix=1",
PREFIX+"FRAME index=6 pts_us=240000 crc=8b721252/e7d1e699/dc83a9bf matrix=1",
PREFIX+"FRAME index=7 pts_us=280000 crc=db0b7f3d/2ab1dd0e/790bfd51 matrix=1",
PREFIX+"COMPLETE bytes=10061 decoded=8 callback_presented=8 actual_read_seek_size=1 file_closed=1 held_released=1 reuse=6",
PREFIX+"STOP decoded=4 presented=3 immediate_stop=1 file_closed=1 pool_released=1",
PREFIX+"PRESENTER fail_return=1 caught_exception=1 file_closed_twice=1 pool_released_twice=1",
PREFIX+"PATH nine_unsafe=1 null_presenter=1 missing=1 no_decode=1",
PREFIX+"BOUNDS tiny=1 oversize=1 malformed=1 actual_close=3 no_decode=1",
PREFIX+"RECOVER fresh_file_decode=8 file_closed=1 pool_released=1",
PREFIX+"PASS rc=0 (bounded local file)"
]
def expected(native):
    if not native:return EXPECTED
    return [PREFIX+"SD_MOUNT real_whb_mount=1"]+EXPECTED[:-1]+[PREFIX+"SD_UNMOUNT real_whb_unmount=1"]+EXPECTED[-1:]
def classify(text,native=False):
    got=[x for x in text.splitlines() if x.startswith(PREFIX)]
    return got==expected(native),got
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--native",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
    if a.self_test:
        for mode in (False,True):
            lines=expected(mode);assert classify("\n".join(lines),mode)[0]
            assert not classify("\n".join(lines),not mode)[0]
            for i in range(len(lines)):
                assert not classify("\n".join(lines[:i]+lines[i+1:]),mode)[0]
                assert not classify("\n".join(lines[:i]+[lines[i]]+lines[i:]),mode)[0]
        print(PREFIX+"ORACLE_SELF_TEST_PASS");return
    if not a.log:p.error("log richiesto")
    if not classify(a.log.read_text(),a.native)[0]:raise SystemExit("Oracolo local file non corrispondente")
if __name__=="__main__":main()
