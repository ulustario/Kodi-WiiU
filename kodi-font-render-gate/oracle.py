#!/usr/bin/env python3
"""Strict complete original glyph render probe records; no pass marker alone."""
import argparse,re
from pathlib import Path
P="KODI_FONT_RENDER_"
def classify(raw):
 rows=[]
 for line in raw.splitlines():
  if "[OSConsole] " in line:line=line.split("[OSConsole] ",1)[1]
  line=line.strip()
  if line.startswith(P):rows.append(line)
 if len(rows)!=7 or rows[-1]!=P+"PASS rc=0":return False
 load=re.fullmatch(P+r"LOAD original=1 baseline=(\d+) atlas_lazy=1 glyphs=14",rows[0])
 if not load or not 1<=int(load[1])<32:return False
 identity=None;covered_first=None
 for i in range(3):
  m=re.fullmatch(P+r"PHASE phase=(\d+) glyphs=(\d+) vertices=(\d+) cached=(\d+) atlas=(\d+)x(\d+) id=(\d+) same=1 pixels=8192 expected_covered=(\d+) actual_covered=(\d+) max=(\d+) background_bad=0 ok=1",rows[i+1])
  if not m:return False
  phase,glyphs,vertices,cached,w,h,tid,want,got,error=map(int,m.groups())
  if phase!=i or glyphs!=(3,2,3)[i] or vertices!=glyphs*4 or cached!=(4,5,5)[i] or not (w>0 and h>0 and not(w&(w-1)) and not(h&(h-1)) and w*h<=4*1024*1024) or not tid or not 0<want<=glyphs*16*24 or got!=want or error>2:return False
  if i==0:identity=(w,h,tid);covered_first=want
  elif identity!=(w,h,tid):return False
  if i==2 and want!=covered_first:return False
 if rows[4]!=P+"RELEASE deferred=1 pending=1 atlas_freed=1 index_freed=1":return False
 if rows[5]!=P+"CLEANUP shader=1 framebuffer=1":return False
 return True
def selftest():
 rows=[P+"LOAD original=1 baseline=20 atlas_lazy=1 glyphs=14"]
 for i in range(3):
  rows.append(P+f"PHASE phase={i} glyphs={(3,2,3)[i]} vertices={(12,8,12)[i]} cached={(4,5,5)[i]} atlas=512x32 id=7 same=1 pixels=8192 expected_covered={(180,100,180)[i]} actual_covered={(180,100,180)[i]} max=1 background_bad=0 ok=1")
 rows += [P+"RELEASE deferred=1 pending=1 atlas_freed=1 index_freed=1",P+"CLEANUP shader=1 framebuffer=1",P+"PASS rc=0"]
 assert classify("\n".join(rows))
 for i in range(len(rows)):assert not classify("\n".join(rows[:i]+rows[i+1:]))
 for old,new in (("max=1","max=3"),("background_bad=0","background_bad=1"),("actual_covered=180","actual_covered=179"),("id=7","id=0"),("cached=4","cached=3"),("atlas_freed=1","atlas_freed=0")):
  assert not classify("\n".join(rows).replace(old,new,1))
 print("KODI_FONT_RENDER_ORACLE_UNIT_PASS rows=7 negatives=13")
def main():
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
 if a.self_test:selftest();return 0
 if a.log is None:p.error("log required")
 return 0 if classify(a.log.read_text()) else 1
if __name__=="__main__":raise SystemExit(main())
