#!/usr/bin/env python3
"""Oracolo sequenza reale stress: non tratta un PASS come prova sufficiente."""
import argparse,re
from pathlib import Path
P="KODI_UNIFORM_STRESS_"
def model(a,b,la,lb):
 rows=[]
 def get(stage,seq,prog,loc):
  rows.extend(P+f"GET stage={stage} seq={seq} program={prog} which={i} loc={n}" for i,n in enumerate(loc))
 def set_(stage,seq,prog,loc):
  rows.extend(P+f"SET stage={stage} seq={seq} program={prog} which={i} loc={n} words=16" for i,n in enumerate(loc))
  get("after-set",seq,prog,loc)
 for i in range(16):
  if i:get("before-repeat",i,a,la)
  set_("repeat",i,a,la)
 rows.append(P+"STAGE repeat=16 matrices=48 exact=1")
 for i in range(16):
  rows.append(P+f"HEAP seq={i} exact=1")
  get("after-heap",i,a,la)
  if i:get("after-heap",i,b,lb)
  set_("heap",i+16,a,la);set_("heap",i+32,b,lb)
 rows.append(P+"STAGE heap=16 matrices=96 exact=1")
 for i in range(8):
  rows += [P+f"READ_BEGIN seq={i} bytes=1639680",P+f"READ_END seq={i} pixels=409920 max_error=0 guards=1 gl=0"]
  get("after-read",i,a,la);get("after-read",i,b,lb)
  get("after-present",i,a,la);get("after-present",i,b,lb)
  set_("read",i+48,a,la);set_("read",i+56,b,lb)
 rows += [P+"STAGE read=8 matrices=48 pixels=3279360 guards=1 exact=1",
          P+"CLEANUP framebuffer=1 program_b=1 program_a=1",P+"PASS rc=0"]
 return rows
def classify(log):
 lines=log.splitlines();rows=[];term=[];exits=[]
 for i,line in enumerate(lines):
  if "The title terminated the process by calling coreinit.exit(" in line:exits.append((i,line))
  if "[OSConsole] " not in line:continue
  x=line.split("[OSConsole] ",1)[1].strip()
  if not x.startswith(P):continue
  rows.append(x)
  if x==P+"PASS rc=0":term.append(i)
 programs={}
 for row in rows:
  if m:=re.fullmatch(P+r"SET stage=repeat seq=0 program=(\d+) which=(\d+) loc=(\d+) words=16",row):
   prog,i,loc=map(int,m.groups());programs.setdefault(prog,{})[i]=loc
  if m:=re.fullmatch(P+r"SET stage=heap seq=32 program=(\d+) which=(\d+) loc=(\d+) words=16",row):
   prog,i,loc=map(int,m.groups());programs.setdefault(prog,{})[i]=loc
 if len(programs)!=2:return False
 (a,aa),(b,bb)=programs.items()
 if not a or not b or set(aa)!={0,1,2} or set(bb)!={0,1,2} or len(set(aa.values()))!=3 or len(set(bb.values()))!=3:return False
 want=model(a,b,[aa[i] for i in range(3)],[bb[i] for i in range(3)])
 if len(rows)!=len(want):return False
 for got,exp in zip(rows,want):
  if not re.fullmatch(re.escape(exp).replace("max_error=0","max_error=[01]"),got):return False
 return len(exits)==len(term)==1 and exits[0][0]>term[0] and exits[0][1].endswith("coreinit.exit(0)") and "CEMU_PPC_TRAP_TAKEN" not in log and "Segmentation fault" not in log
def selftest():
 rows=["[OSConsole] "+x for x in model(1,2,[4,5,6],[4,5,6])]+["The title terminated the process by calling coreinit.exit(0)"]
 assert classify("\n".join(rows))
 for i in range(len(rows)):assert not classify("\n".join(rows[:i]+rows[i+1:]))
 assert not classify("\n".join(rows).replace("guards=1","guards=0",1))
 assert not classify("\n".join(rows).replace("max_error=0","max_error=2",1))
 print("KODI_UNIFORM_STRESS_ORACLE_UNIT_PASS rows="+str(len(rows))+" negatives="+str(len(rows)+2))
def main():
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
 if a.self_test:selftest();return 0
 if a.log is None:p.error("log richiesto")
 return 0 if classify(a.log.read_text()) else 1
if __name__=="__main__":raise SystemExit(main())
