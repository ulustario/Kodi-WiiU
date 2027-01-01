#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Strict Cemu-specific HLE oracle, not ASIC behavior/timing."""
import argparse
from pathlib import Path
P="KODI_H264_720_"
CRC=[["b0ddd367","d10147a0","9c19287d"],["45e94dac","395b7c75","0e9bf826"],["94eb04d4","b80e1c47","029ffb47"],["c3b15031","f99e25c1","9526052a"],["9193397b","0bc48f3e","3e7405ea"],["534e25e4","1981fff5","0c172755"],["ca54e683","e545fad0","a9a14ae2"],["9c27f75b","ff08fe3b","1eae8838"]]
def expected():
 rows=["SPS offset=6 length=27","ABI width=1280 height=720 pitch=1280 work=18433095 align=1024 profile=66 level=31 fps=30"]
 for cycle in range(2):
  rows += [f"FRAME cycle={cycle} index={i} pts={i*3000} pitch=1280 crc={'/'.join(c)} guards=1" for i,c in enumerate(CRC)]
  rows += [f"DRAIN cycle={cycle} sent=8 before_end={8 if cycle==0 else 3} after_end=8 ok=1",f"CLOSE cycle={cycle} closed=1 work_guards=1 ok=1"]
 rows += ["PASS rc=0 (OS API only, not ASIC or throughput proof)"]
 return [P+x for x in rows]
def classify(log):
 rows=[x.strip() for x in log.splitlines() if x.strip().startswith(P)]
 return rows==expected()
def selftest():
 rows=expected();assert classify("\n".join(rows))
 for i in range(len(rows)):assert not classify("\n".join(rows[:i]+rows[i+1:]))
 for old,new in (("guards=1","guards=0"),("work=18433095","work=0"),("before_end=3","before_end=8"),("pts=21000","pts=21001")):
  assert not classify("\n".join(rows).replace(old,new,1))
 print(f"KODI_H264_720_ORACLE_UNIT_PASS rows={len(rows)} negatives={len(rows)+4}")
def main():
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
 if a.self_test:selftest();return 0
 if a.log is None:p.error("log richiesto")
 return 0 if classify(a.log.read_text()) else 1
if __name__=="__main__":raise SystemExit(main())
