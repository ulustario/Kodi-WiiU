#!/usr/bin/env python3
"""Oracolo diagnostico: elenco FS reale, due slot originali, decoder negativo e otto frame."""
import argparse,re
from pathlib import Path
P="KODI_SD_BROWSER_"
CRC=("2f363f3a,3d5fa1e3,22439648","102573f0,d316c2e2,b144c407",
 "fb49a407,62e49376,362b0468","4928363f,8fd948ca,a74cff5f",
 "bfa067d9,174a3cb5,066219e4","84612307,76e5c85b,68aec7e2",
 "8b721252,e7d1e699,dc83a9bf","db0b7f3d,2ab1dd0e,790bfd51")
def expected(dots=False):
 rows=[
  "BOUNDS checks=101066 actual=1",
  "SETTINGS original=1 loaded=1 autoplay=0 writes=0",
  "MENU_PIXELS samples=6 max_error=0 focus=51",
  "MENU original=1 menu_presents=1 fbo=854x480",
  "MOUNT actual_whb=1 owned=1",
  "DIR status=0,0,-2,0,0 raw="+("6 fixtures=f dots=3 rejected=2,0,2" if dots else "4 fixtures=f dots=0 rejected=0,0,2"),
  "LIST count=2 sorted=1 stable=1 bounds_rejected=2 original_fs=1",
  "SLOT index=0 name=malformed.mp4 bytes=64 control=51",
  "SLOT index=1 name=sample.mp4 bytes=10061 control=52",
  "VPAD real_poll=1 physical_unverified=1",
  "SELECTION slot=0 control=51 name=malformed.mp4 touch_route=1 synthetic=1",
  "MALFORMED name=malformed.mp4 unsupported=1 decoded=0 callbacks=0 file_closed=1",
  "MENU_PIXELS samples=6 max_error=0 focus=52",
  "SELECTION slot=1 control=52 name=sample.mp4 original_action=1",
  "FIXTURE bytes=10061 crc=d764e49b actual_stdio=1 closed=1"]
 for i,c in enumerate(CRC):
  rows += [f"VIDEO_PIXELS index={i} pixels=409920 max_error=0",f"FRAME index={i} pts_us={i*40000} crc={c} mirrored=1"]
 rows += ["PLAYBACK_PASS status=complete decoded=8 presented=8 reused=6 retained=1 pool_released=1 file_closed=1",
  "UNMOUNT actual_whb=1 reopen_blocked=1 dir_blocked=1 owned=0",
  "MENU_PIXELS samples=6 max_error=0 focus=52","MENU_RESTORED original=1","TEARDOWN_PASS all_started=1 released=1",
  "PASS rc=0 (controlled SD listing and selection diagnostic, no filename rendering or physical verification)"]
 return [P+x for x in rows]
def classify(log):
 rows=[x.strip() for x in log.splitlines() if x.strip().startswith(P)]
 for dots in (False,True):
  want=expected(dots)
  if len(rows)==len(want) and all(re.fullmatch(re.escape(exp).replace("max_error=0","max_error=[0-3]"),got) for got,exp in zip(rows,want)):return True
 return False
def selftest():
 rows=expected();assert classify("\n".join(rows));assert classify("\n".join(expected(True)))
 for i in range(len(rows)):assert not classify("\n".join(rows[:i]+rows[i+1:]))
 for old,new in (("sorted=1","sorted=0"),("control=52","control=51"),("callbacks=0","callbacks=1"),
  ("max_error=0","max_error=4"),("dir_blocked=1","dir_blocked=0"),("fixtures=f","fixtures=7")):
  assert not classify("\n".join(rows).replace(old,new,1))
 print(f"KODI_SD_BROWSER_ORACLE_UNIT_PASS rows={len(rows)} negatives={len(rows)+6}")
def main():
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
 if a.self_test:selftest();return 0
 if a.log is None:p.error("log richiesto")
 return 0 if classify(a.log.read_text()) else 1
if __name__=="__main__":raise SystemExit(main())
