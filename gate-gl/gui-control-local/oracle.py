#!/usr/bin/env python3
"""Oracolo indipendente timing e pixel dei widget locali reali."""
import re
def chk(n):return "KODI_GUI_CONTROL_CHECK "+n+" PASS"
EDGE=((31,13,7,255),(96,160,224,255),(220,90,30,255),(200,20,90,255),(50,210,110,255),(30,180,210,255))
SECOND=((12,34,56,255),(78,90,12,255),(90,12,78,255),(120,66,33,255),(60,110,220,255),(210,30,180,255))
def expected():
 rows=[("exact","KODI_GUI_CONTROL_START provider=actual_local_manager")]
 def check(*names):rows.extend(("exact",chk(n)) for n in names)
 def roi(phase):
  pos=((8,8),(16,8),(24,8),(8,24),(16,24),(24,24),(1,1),(30,30))
  data=SECOND if phase in (1,3) else EDGE
  if phase==5:data=tuple(tuple((v*v+127)//255 for v in c[:3])+(255,) for c in EDGE)
  rows.extend(("pixel",(phase,x,y,data[i] if i<6 else (26,51,77,102))) for i,(x,y) in enumerate(pos))
 check("shaders","manager_open","alloc_first");roi(0);check("frame0_gpu","before_delay","frame1");roi(1);check("frame1_gpu","loop1");roi(2);check("loop1_gpu","last_frame");roi(3);check("last_gpu","finite_stop","filename_change","raw_alloc");roi(4);check("raw_gpu","hide");rows.append(("hidden","dynamic"));check("hidden_free","show","old_deferred","old_freed","diffuse_alloc");roi(5);check("diffuse_gpu","missing_change");rows.append(("hidden","missing"));check("missing_failed","diffuse_deferred","diffuse_freed");rows.append(("hidden","large"));check("large_fail_closed","manager_cleanup","shader_cleanup")
 rows.extend([("exact","KODI_GUI_CONTROL_RESULT checks=29 failure=0"),("exact","KODI_GUI_CONTROL_PASS")]);return rows
def verify(log):
 actual=[l.split("[OSConsole] ",1)[1] for l in log.splitlines() if "[OSConsole] KODI_GUI_CONTROL_" in l]
 want=expected()
 if len(actual)!=83 or len(want)!=83:return False
 for line,(kind,ref) in zip(actual,want):
  if kind=="exact":
   if line!=ref:return False
  elif kind=="hidden":
   m=re.fullmatch(rf"KODI_GUI_CONTROL_HIDDEN kind={ref} begin=0 draw=0 end=0 got=(\d+),(\d+),(\d+),(\d+)",line)
   if not m or any(not 0<=a<=255 or abs(a-b)>3 for a,b in zip(map(int,m.groups()),(26,51,77,102))):return False
  else:
   p,x,y,c=ref;m=re.fullmatch(rf"KODI_GUI_CONTROL_PIXEL phase={p} xy={x},{y} got=(\d+),(\d+),(\d+),(\d+)",line)
   if not m or any(not 0<=a<=255 or abs(a-b)>3 for a,b in zip(map(int,m.groups()),c)):return False
 return True
def self_test():
 sample=[]
 for kind,ref in expected():
  if kind=="exact":sample.append(ref)
  elif kind=="hidden":sample.append("KODI_GUI_CONTROL_HIDDEN kind="+ref+" begin=0 draw=0 end=0 got=26,51,77,102")
  else:
   p,x,y,c=ref;sample.append(f"KODI_GUI_CONTROL_PIXEL phase={p} xy={x},{y} got="+",".join(map(str,c)))
 def use(rows):return verify("\n".join("[OSConsole] "+row for row in rows))
 assert use(sample)
 for i in range(len(sample)):assert not use(sample[:i]+sample[i+1:]) and not use(sample[:i]+sample[i:i+1]+sample[i:])
 wrong=list(sample);i=next(i for i,v in enumerate(wrong) if "got=31,13,7,255" in v);wrong[i]=wrong[i].replace("31,13,7,255","255,0,0,0");assert not use(wrong)
 wrong=list(sample);i=next(i for i,v in enumerate(wrong) if "hidden_free PASS" in v);wrong[i]=wrong[i].replace(" PASS"," FAIL");assert not use(wrong)
 wrong=list(sample);i=next(i for i,v in enumerate(wrong) if "KODI_GUI_CONTROL_HIDDEN" in v);wrong[i]=wrong[i].replace("draw=0","draw=1");assert not use(wrong)
 print("KODI_GUI_CONTROL_ORACLE_SELF_TEST_PASS markers=83 roi=48 hidden=3 negative=169")
if __name__=="__main__":self_test()
