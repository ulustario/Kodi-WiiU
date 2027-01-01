#!/usr/bin/env python3
"""Oracolo indipendente di sequenza e pixel del bootstrap; nessun PASS da solo."""
import argparse,re
from pathlib import Path
P="KODI_LOCAL_APP_"
CRCS=("2f363f3a,3d5fa1e3,22439648","102573f0,d316c2e2,b144c407",
"fb49a407,62e49376,362b0468","4928363f,8fd948ca,a74cff5f",
"bfa067d9,174a3cb5,066219e4","84612307,76e5c85b,68aec7e2",
"8b721252,e7d1e699,dc83a9bf","db0b7f3d,2ab1dd0e,790bfd51")
def expected():
 rows=[P+"SETTINGS original=1 loaded=1 autoplay=0 writes=0",
 P+"MENU_PIXELS samples=6 max_error=0 focus=51",
 P+"MENU original=1 menu_presents=1 fbo=854x480",
 P+"VPAD real_poll=1 physical_unverified=1"]
 for frames,status,focus in ((8,"complete",51),(2,"stopped",52)):
  rows.append(P+"TOUCH play=1 real_route=1 synthetic=1")
  for i in range(frames):
   rows += [P+f"VIDEO_PIXELS index={i} pixels=409920 max_error=0",
            P+f"FRAME index={i} pts_us={i*40000} crc={CRCS[i]} mirrored=1"]
  rows += [P+f"PLAYBACK_PASS status={status} decoded=8 presented={frames} reused=6 retained=1 pool_released=1",
   P+f"MENU_PIXELS samples=6 max_error=0 focus={focus}",P+"MENU_RESTORED original=1"]
 rows += [P+"TOUCH back=1 real_route=1 synthetic=1",P+"TEARDOWN_PASS all_started=1 released=1",
 P+"PASS rc=0 (no general file browser, audio, network or physical verification)"]
 return rows
def classify(log):
 lines=[x.rstrip() for x in log.splitlines() if x.startswith(P)]
 want=expected()
 if len(lines)!=len(want):return False
 for line,expected_line in zip(lines,want):
  if "max_error=0" in expected_line:
   pattern=re.escape(expected_line).replace("max_error=0","max_error=[0-3]")
   if not re.fullmatch(pattern,line):return False
  elif line!=expected_line:return False
 return True
def selftest():
 rows=expected();assert classify("\n".join(rows))
 assert classify("\n".join(x.replace("max_error=0","max_error=3") for x in rows))
 for i,x in enumerate(rows):
  assert not classify("\n".join(rows[:i]+rows[i+1:]))
  assert not classify("\n".join(rows[:i]+[x]+rows[i:]))
  assert not classify("\n".join(rows[:i]+[x+" invalid"]+rows[i+1:]))
 assert not classify("\n".join(x.replace("max_error=0","max_error=4") for x in rows))
 print(f"{P}ORACLE_SELFTEST_PASS markers={len(rows)} video_pixels=4099200 menu_samples=18 negative={3*len(rows)+1}")
def main():
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
 if a.self_test:selftest();return
 if not a.log:p.error("log richiesto")
 if not classify(a.log.read_text()):raise SystemExit("Oracolo app integrata non corrispondente")
if __name__=="__main__":main()
