#!/usr/bin/env python3
"""Oracolo classe originale FFmpegExtraData, diagnostica delle divergenze."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_EXTRADATA_"
EXPECTED=[
PREFIX+"EMPTY actual_ffmpeg601=1 default_null=1 zero_size_allocated=1 equal_empty=1 zero_padding=1",
PREFIX+"COPY deep_copy=1 independent_mutation=1 equality=1 initial_padding_zero=1",
PREFIX+"MOVE constructor_source_empty=1 original_assignment_swap=1 self_move_preserved=1",
PREFIX+"ORIGINAL shrink_reuses=1 stale_padding_observed=1 fresh_copy_zero=1 growing_realloc_zero=1",
PREFIX+"TAKE pointer_transferred=1 source_reset=1 repeated_null=1 caller_free=1 original_empty_copy=1",
PREFIX+"PASS rc=0 (original FFmpegExtraData ownership)"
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
