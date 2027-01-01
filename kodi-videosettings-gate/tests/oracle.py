#!/usr/bin/env python3
"""Oracolo classe originale completa CVideoSettings."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_VIDEOSETTINGS_"
EXPECTED=[
PREFIX+"DEFAULT full_original_class=1 fields=29 default_equality=1",
PREFIX+"COMPARE individual_field_differences=29 symmetric=1 copy_equal=1",
PREFIX+"FORMAT real_fmt91=1 interlace=17 scaling=19 tone=4 original_spline32=1 invalid_sentinels_throw=3",
PREFIX+"SETTERS all_nine=1 underlying_reference=1 noncopyable=1",
PREFIX+"LOCKS actual_recursive_mutex=1 concurrent_view_tuple=1 final_coherent=1",
PREFIX+"PASS rc=0 (full original class)"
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
    if not ok:raise SystemExit("Oracolo VideoSettings non corrispondente: "+repr(got))
    print(PREFIX+"HOST_ORACLE_PASS")
if __name__=="__main__":main()
