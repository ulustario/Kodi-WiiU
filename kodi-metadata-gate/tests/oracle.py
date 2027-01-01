#!/usr/bin/env python3
"""Oracolo metodi originali CDVDVideoCodecFFmpeg::UpdateName, ProcessInfo, DataCacheCore, diagnostica delle divergenze."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_METADATA_"
EXPECTED=[
PREFIX+"DECODE actual_ffmpeg601=1 h264_open=1 frame=96x48 yuv420p=1 crc3=1",
PREFIX+"NAME original_update=1 ff_h264=1 hardware_null=1 process_cache_propagation=1",
PREFIX+"PROPERTIES decoded_dimensions=1 decoded_pixel_format=1 cache_independent=1 repropagation=1",
PREFIX+"NO_CACHE original_null_branch=1 local_metadata=1 hardware_null=1",
PREFIX+"LOCKS actual_recursive_mutex=1 thread_reader_writer=1 paired_dimensions=1 final_cache_coherent=1",
PREFIX+"PASS rc=0 (bounded original software metadata)"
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
    if not ok:raise SystemExit("Oracolo metadata non corrispondente: "+repr(got))
    print(PREFIX+"HOST_ORACLE_PASS")
if __name__=="__main__":main()
