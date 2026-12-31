#!/usr/bin/env python3
"""Oracolo indipendente dei payload decoded, errori reali CLog e lettore precedente."""
from pathlib import Path
import argparse,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"kodi-xbt-gate"/"tests"))
import oracle as reader
def check(n):return "KODI_UNPACK_CHECK "+n+" PASS"
ERRORS=("CTextureBundleXBT: failed to decompress frame with 37 unpacked bytes to 256 bytes",
        "CTextureBundleXBT: failed to decompress frame with 1 unpacked bytes to 256 bytes",
        "CTextureBundleXBT: failed to decompress frame with 39 unpacked bytes to 255 bytes",
        "CTextureBundleXBT: failed to decompress frame with 39 unpacked bytes to 257 bytes",
        "CTextureBundleXBT: error loading frame",
        "CTextureBundleXBT: error loading frame")
def markers():
    out=[check("raw_open"),"KODI_UNPACK_PAYLOAD raw bytes=24 fnv=c45835f9",check("raw_bytes"),
         check("packed_open"),"KODI_UNPACK_PAYLOAD packed bytes=256 fnv=deb16045",check("packed_bytes")]
    for n in ("packed-truncated.xbt","packed-corrupt.xbt","packed-size-small.xbt","packed-size-large.xbt"):
        out += [check("open_"+n),check("reject_"+n)]
    out += [check("recover_open"),check("invalid_offset"),"KODI_UNPACK_PAYLOAD recover bytes=256 fnv=deb16045",
            check("recover_bytes"),check("closed_reader"),"KODI_UNPACK_RESULT checks=16 failure=0"]
    return out
def verify(log,guest=False):
    rows=[line.split("[OSConsole] ",1)[1] for line in log.splitlines() if "[OSConsole] " in line] if guest else log.splitlines()
    if [r for r in rows if r.startswith("KODI_XBT_")]!=reader.markers():return False
    actual=[r for r in rows if r.startswith("KODI_UNPACK_")]
    expected=markers()
    if guest:expected=["KODI_UNPACK_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures"]+expected+[
        "KODI_UNPACK_GATE_PASS rc=0 (lettore e LZO, non GUI completa)"]
    errors=[r[r.index("CTextureBundleXBT:"):] for r in rows if "CTextureBundleXBT:" in r]
    return actual==expected and errors==list(ERRORS)
def self_test():
    sample=reader.markers()+markers()+["error <general>: "+s for s in ERRORS]
    assert len(markers())==20 and verify("\n".join(sample))
    for i in range(len(sample)):
        assert not verify("\n".join(sample[:i]+sample[i+1:]))
        assert not verify("\n".join(sample[:i]+sample[i:i+1]+sample[i:]))
    guest=["KODI_UNPACK_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures"]+sample+[
        "KODI_UNPACK_GATE_PASS rc=0 (lettore e LZO, non GUI completa)"]
    assert verify("\n".join("[OSConsole] "+x for x in guest),True)
    print("KODI_XBT_UNPACK_ORACLE_SELF_TEST_PASS old=32 new=20 guest=54 errors=6")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("log",type=Path,nargs="?");p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:self_test()
    elif not a.log or not verify(a.log.read_text()):raise SystemExit(1)
    else:print("KODI_XBT_UNPACK_HOST_ORACLE_PASS checks=44")
