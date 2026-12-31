#!/usr/bin/env python3
"""Oracolo indipendente dei campi e payload reali letti dal file XBT."""
from pathlib import Path
import argparse
CHECK=lambda name:"KODI_XBT_CHECK "+name+" PASS"
FRAMES=(
 "KODI_XBT_FRAME name=clock w=3 h=2 fmt=00000010 packed=24 unpacked=24 offset=657 duration=0 alpha=1 fnv=c45835f9 loaded=1",
 "KODI_XBT_FRAME name=animation0 w=2 h=2 fmt=00010010 packed=16 unpacked=16 offset=681 duration=17 alpha=0 fnv=26043aad loaded=1",
 "KODI_XBT_FRAME name=animation1 w=2 h=2 fmt=00000010 packed=16 unpacked=16 offset=697 duration=33 alpha=1 fnv=20af4bc5 loaded=1")
NEG=("bad-magic.xbt","bad-version.xbt","truncated-header.xbt","truncated-payload.xbt",
     "overflow-files.xbt","overflow-frames.xbt","duplicate-path.xbt","before-header.xbt",
     "offset64.xbt","packed64.xbt","zero-width.xbt")
def markers():
    out=[CHECK(n) for n in ("open_valid","header","files","clock_entry","animation_entry")]
    for name,row in zip(("clock","animation0","animation1"),FRAMES):
        out.extend((row,CHECK("frame_"+name)))
    out.extend(CHECK(n) for n in ("load_offset64","load_before_header","load_packed64","load_null","reopen"))
    out.extend(CHECK("reject_"+n) for n in NEG)
    out.extend(CHECK(n) for n in ("reject_missing","recover_valid","recover_payload","close"))
    out.append("KODI_XBT_RESULT checks=28 failure=0")
    return out
def verify(log,guest=False):
    if guest:
        rows=[line.split("[OSConsole] ",1)[1] for line in log.splitlines() if "[OSConsole] " in line]
        rows=[row for row in rows if row.startswith("KODI_XBT_")]
        expected=["KODI_XBT_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures"]+markers()+[
            "KODI_XBT_GATE_PASS rc=0 (lettore bundle, non GUI completa)"]
        return rows==expected
    return [row for row in log.splitlines() if row.startswith("KODI_XBT_")]==markers()
def self_test():
    sample=markers()
    assert len(sample)==32 and verify("\n".join(sample))
    for i,old in enumerate(sample):
        assert not verify("\n".join(sample[:i]+sample[i+1:]))
        assert not verify("\n".join(sample[:i]+[old]+sample[i:]))
    for old,new in (("offset=657","offset=16777216"),("fmt=00010010","fmt=00000010"),
                    ("packed=24","packed=23"),("duration=17","duration=33"),("fnv=c45835f9","fnv=00000000"),
                    ("reject_duplicate-path.xbt PASS","reject_duplicate-path.xbt FAIL"),
                    ("checks=28 failure=0","checks=27 failure=0")):
        bad=list(sample);i=next(i for i,v in enumerate(bad) if old in v);bad[i]=bad[i].replace(old,new,1)
        assert not verify("\n".join(bad))
    guest=["KODI_XBT_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures"]+sample+[
        "KODI_XBT_GATE_PASS rc=0 (lettore bundle, non GUI completa)"]
    g="\n".join("[00] [OSConsole] "+row for row in guest)
    assert verify(g,True) and not verify("\n".join(guest),True)
    print("KODI_XBT_ORACLE_SELF_TEST_PASS markers=32 guest=34 negative=72")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("log",type=Path,nargs="?");p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:self_test()
    elif not a.log or not verify(a.log.read_text()):raise SystemExit(1)
    else:print("KODI_XBT_HOST_ORACLE_PASS checks=28")
