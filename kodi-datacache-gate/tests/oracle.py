#!/usr/bin/env python3
"""Oracolo classe originale completa CDataCacheCore."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_DATACACHE_"
EXPECTED=[
PREFIX+"DEFAULT original_constructor=1 all_cache_groups=1 default_speed_tempo=1",
PREFIX+"AV all_video_fields=1 audio_fields=1 cached_hardware_flag=1",
PREFIX+"CONTENT original_edl=1 cuts=1 scenes=1 chapters=1 independent_copy=1 av_change_consume=1",
PREFIX+"STATE render=1 seek_offset=1 recent_seek=1 speed_tempo=1 frame_advance=1 state_change_consume=1",
PREFIX+"TIME tuple=1 original_current_over_duration=25 invalid_ranges_zero=1",
PREFIX+"LOCKS original_lock=1 concurrent_time_tuple=1",
PREFIX+"RESET all_fields=1 change_flags=1 repeated=1 sequential_only=1",
PREFIX+"PASS rc=0 (full original class, no singleton)"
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
    if not ok:raise SystemExit("Oracolo DataCacheCore non corrispondente: "+repr(got))
    print(PREFIX+"HOST_ORACLE_PASS")
if __name__=="__main__":main()
