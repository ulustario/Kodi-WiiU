#!/usr/bin/env python3
"""Oracolo separato SD: stessi vincoli pixel, vera apertura/chiusura/remount e stop immediato."""
import argparse,re
from pathlib import Path
P="KODI_SD_APP_"
CRCS=("2f363f3a,3d5fa1e3,22439648","102573f0,d316c2e2,b144c407",
"fb49a407,62e49376,362b0468","4928363f,8fd948ca,a74cff5f",
"bfa067d9,174a3cb5,066219e4","84612307,76e5c85b,68aec7e2",
"8b721252,e7d1e699,dc83a9bf","db0b7f3d,2ab1dd0e,790bfd51")
MIRROR="KODI_APP_PADDED_MIRROR logical=854x480 storage=896x480 clip=0,0,1280,719 crop=854/896 clamp=1"
def expected(padded=False):
 def display(stage,index):
  return [P+f"PADDING stage={stage} frame={index} logical=854x480 padding=42x480 pixels=20160 max_error=0 gl=0",MIRROR] if padded else []
 rows=[P+"BOUNDS checks=101066 actual=1",P+"SETTINGS original=1 loaded=1 autoplay=0 writes=0",
       P+"MENU_PIXELS samples=6 max_error=0 focus=51"]+display("menu",0)
 rows += [P+"MENU original=1 menu_presents=1 fbo=854x480",P+"VPAD real_poll=1 physical_unverified=1"]
 for frames,status,decoded,reused,focus in ((8,"complete",8,6,51),(2,"stopped",3,1,52)):
  rows += [P+"TOUCH play=1 real_route=1 synthetic=1",P+"MOUNT actual_whb=1 owned=1",
           P+"FIXTURE bytes=10061 crc=d764e49b actual_stdio=1 closed=1"]
  for i in range(frames):
   rows += [P+f"VIDEO_PIXELS index={i} pixels=409920 max_error=0"]+display("video",i)
   rows += [P+f"FRAME index={i} pts_us={i*40000} crc={CRCS[i]} mirrored=1"]
  rows += [P+f"PLAYBACK_PASS status={status} decoded={decoded} presented={frames} reused={reused} retained=1 pool_released=1 file_closed=1",
           P+"UNMOUNT actual_whb=1 reopen_blocked=1 owned=0",
           P+f"MENU_PIXELS samples=6 max_error=0 focus={focus}"]+display("menu",0)+[P+"MENU_RESTORED original=1"]
 rows += [P+"TOUCH back=1 real_route=1 synthetic=1",P+"TEARDOWN_PASS all_started=1 released=1",
          P+"PASS rc=0 (fixed synthetic SD, no general media, network or physical verification)"]
 return rows
def classify(log,padded=False):
 lines=[x.rstrip() for x in log.splitlines() if x.startswith(P) or x.startswith("KODI_APP_PADDED_MIRROR ")]
 want=expected(padded)
 if len(lines)!=len(want):return False
 for line,e in zip(lines,want):
  if "max_error=0" in e:
   bound="[0-1]" if e.startswith(P+"PADDING ") else "[0-3]"
   if not re.fullmatch(re.escape(e).replace("max_error=0","max_error="+bound),line):return False
  elif line!=e:return False
 return True
def selftest():
 for padded in (False,True):
  rows=expected(padded)
  assert classify("\n".join(rows),padded)
  assert classify("\n".join(x.replace("max_error=0","max_error=1" if x.startswith(P+"PADDING ") else "max_error=3") for x in rows),padded)
  for i,x in enumerate(rows):
   assert not classify("\n".join(rows[:i]+rows[i+1:]),padded)
   assert not classify("\n".join(rows[:i]+[x]+rows[i:]),padded)
   assert not classify("\n".join(rows[:i]+[x+" invalid"]+rows[i+1:]),padded)
  assert not classify("\n".join(x.replace("max_error=0","max_error=4") for x in rows),padded)
  assert not classify("\n".join(rows).replace("status=stopped decoded=3","status=stopped decoded=8"),padded)
  assert not classify("\n".join(rows).replace("reopen_blocked=1","reopen_blocked=0"),padded)
  if padded:assert not classify("\n".join(rows).replace("padding=42x480 pixels=20160 max_error=0","padding=42x480 pixels=20160 max_error=2"),padded)
  print(f"{P}ORACLE_SELFTEST_PASS padded={int(padded)} markers={len(rows)} video_pixels=4099200 menu_samples=18")
def main():
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--padded",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
 if a.self_test:selftest();return
 if not a.log:p.error("log richiesto")
 if not classify(a.log.read_text(),a.padded):raise SystemExit("Oracolo app SD non corrispondente")
if __name__=="__main__":main()
