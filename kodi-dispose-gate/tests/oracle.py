#!/usr/bin/env python3
"""Oracolo metodi originali CDVDVideoCodecFFmpeg::Dispose/FilterClose, diagnostica delle divergenze."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_DISPOSE_"
EXPECTED=[
PREFIX+"EMPTY actual_ffmpeg601=1 fresh_idempotent=1 hardware_null=1",
PREFIX+"LIVE actual_h264_open=1 three_frames=1 filter_graph=1 queued_ref_moved=1",
PREFIX+"RELEASE all_codec_pointers_null=1 decoded_filtered_freed_once=1 external_output_queued_retained=1",
PREFIX+"LIFETIME repeated_no_double_free=1 external_release_once=1 partial_allocation_cleanup=1",
PREFIX+"PASS rc=0 (original bounded software Dispose)"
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
