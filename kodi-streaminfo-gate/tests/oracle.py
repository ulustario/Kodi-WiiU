#!/usr/bin/env python3
"""Oracolo classe originale CDVDStreamInfo, diagnostica delle divergenze."""
import argparse
from pathlib import Path
PREFIX="KODI_WIIU_STREAMINFO_"
EXPECTED=[
PREFIX+"DEFAULT codec_none=1 ids_default=1 no_data=1 no_crypto_addon=1",
PREFIX+"COPY hint_fields=1 extradata_deep=1 shared_metadata=1 compare_without_extradata=1 assign_clear_data=1",
PREFIX+"EQUAL ids_mask=1 original_ignored_fields=1 audio_difference=1 color_difference=1",
PREFIX+"HDR rational_equivalent=1 primaries_difference=1 luminance_difference=1 light_difference=1 dovi_difference=1 null_metadata_difference=1",
PREFIX+"CLEAR original_demuxerid_retained=1 ref_released=1 fields_reset=1 self_assign=1 null_crypto_only=1",
PREFIX+"PASS rc=0 (original hint-to-hint ownership)"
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
