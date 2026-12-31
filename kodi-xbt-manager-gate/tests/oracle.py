#!/usr/bin/env python3
"""Oracolo reale manager locale; conserva intatti i due oracoli precedenti."""
from pathlib import Path
import argparse,importlib.util
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("unpack_oracle",ROOT/"kodi-xbt-unpack-gate/tests/oracle.py")
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
def check(n):return "KODI_XBT_MANAGER_CHECK "+n+" PASS"
def markers():
    out=[check(n) for n in ("local_url","xbt_alias","real_url_options","open_local","same_reader","list_alias","has_alias")]
    out += ["KODI_XBT_MANAGER_PAYLOAD raw bytes=24 fnv=c45835f9",check("raw_manager_bytes"),check("distinct_reader"),
            "KODI_XBT_MANAGER_PAYLOAD packed bytes=256 fnv=deb16045",check("packed_manager_bytes")]
    out += [check(n) for n in ("missing","malformed","failure_preserves_out","unsupported_scheme","nested_scheme","embedded_null",
                              "release_closes_retained","other_reader_alive","reopen_new_object")]
    out += ["KODI_XBT_MANAGER_PAYLOAD reopen bytes=24 fnv=c45835f9",check("reopen_bytes"),
            check("double_release"),check("close_all"),"KODI_XBT_MANAGER_RESULT checks=22 failure=0"]
    return out
START="KODI_XBT_MANAGER_START provider=OSMutex endian=big pointer=32 path=fs:/vol/content/xbt-fixtures"
FINAL="KODI_XBT_MANAGER_GATE_PASS rc=0 (bundle locale, non GUI completa)"
TIMESTAMP="KODI_XBT_MANAGER_TIMESTAMP PASS (actual host file mtime)"
def verify(log,guest=False):
    # Il nuovo spazio di marcatori ha un prefisso figlio di KODI_XBT_;
    # l'oracolo originale resta esatto sul sottoinsieme precedente.
    old="\n".join(l for l in log.splitlines() if not (("[OSConsole] KODI_XBT_MANAGER_" in l) if guest else l.startswith("KODI_XBT_MANAGER_")))
    if not prior.verify(old,guest):return False
    rows=[l.split("[OSConsole] ",1)[1] for l in log.splitlines() if "[OSConsole] " in l] if guest else log.splitlines()
    actual=[l for l in rows if l.startswith("KODI_XBT_MANAGER_")]
    return actual==([START]+markers()+[FINAL] if guest else markers()+[TIMESTAMP])
def self_test():
    prior.self_test()
    old=prior.reader.markers()+prior.markers()+["ERROR <general>: "+s for s in prior.ERRORS]
    sample=old+markers()+[TIMESTAMP]
    assert len(markers())==26 and verify("\n".join(sample))
    for i in range(len(sample)):
        assert not verify("\n".join(sample[:i]+sample[i+1:]))
        assert not verify("\n".join(sample[:i]+sample[i:i+1]+sample[i:]))
    guest=[START,"KODI_UNPACK_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures"]+old+[
        "KODI_UNPACK_GATE_PASS rc=0 (lettore e LZO, non GUI completa)"]+markers()+[FINAL]
    assert verify("\n".join("[OSConsole] "+l for l in guest),True)
    assert not verify("\n".join(guest),True)
    print("KODI_XBT_MANAGER_ORACLE_SELF_TEST_PASS old=54 new=28 guest=82 errors=6 timestamp=host")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("log",type=Path,nargs="?");p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:self_test()
    elif not a.log or not verify(a.log.read_text()):raise SystemExit(1)
    else:print("KODI_XBT_MANAGER_HOST_ORACLE_PASS checks=67")
