#!/usr/bin/env python3
"""Oracolo della ricorsione, exit/restore e contesa a due thread."""
from pathlib import Path
import argparse
CHECKS=("initial","first_lock","recursive_try","exit_leave_one","exit_all","restore_all",
 "balanced","exit_unlocked","guard_owned","guard_released","denied_depth_two","denied_depth_one",
 "blocking_acquire","worker_released","reacquire","final_unlocked")
def markers():return ["KODI_CRITICAL_CHECK "+s+" PASS" for s in CHECKS]+["KODI_CRITICAL_RESULT checks=16 failure=0"]
def verify(log,guest=False):
    if guest:
        rows=[l.split("[OSConsole] ",1)[1] for l in log.splitlines() if "[OSConsole] " in l]
        expected=["KODI_CRITICAL_START provider=OSMutex endian=big pointer=32"]+markers()+[
            "KODI_CRITICAL_GATE_PASS rc=0 (mutex ricorsivo, non condition variable)"]
    else:rows=log.splitlines();expected=markers()
    return [l for l in rows if l.startswith("KODI_CRITICAL_")]==expected
def self_test():
    sample=markers()
    assert len(sample)==17 and verify("\n".join(sample))
    for i in range(len(sample)):
        assert not verify("\n".join(sample[:i]+sample[i+1:]))
        assert not verify("\n".join(sample[:i]+sample[i:i+1]+sample[i:]))
        assert not verify("\n".join(sample[:i]+[sample[i].replace("PASS","FAIL").replace("failure=0","failure=1")]+sample[i+1:]))
    guest=["KODI_CRITICAL_START provider=OSMutex endian=big pointer=32"]+sample+[
        "KODI_CRITICAL_GATE_PASS rc=0 (mutex ricorsivo, non condition variable)"]
    assert verify("\n".join("[OSConsole] "+l for l in guest),True)
    assert not verify("\n".join(guest),True)
    print("KODI_CRITICAL_ORACLE_SELF_TEST_PASS host=17 guest=19 negative=52")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("log",type=Path,nargs="?");p.add_argument("--self-test",action="store_true");a=p.parse_args()
    if a.self_test:self_test()
    elif not a.log or not verify(a.log.read_text()):raise SystemExit(1)
    else:print("KODI_CRITICAL_HOST_ORACLE_PASS checks=16")
