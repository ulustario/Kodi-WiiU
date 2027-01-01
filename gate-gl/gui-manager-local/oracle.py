#!/usr/bin/env python3
"""Oracolo indipendente del wrapper e manager cache locale, 24 pixel."""
import re
def chk(n):return "KODI_GUI_MANAGER_CHECK "+n+" PASS"
def expected():
 rows=[("exact","KODI_GUI_MANAGER_START provider=actual_GX2GL_XBT")]
 def check(*names):rows.extend(("exact",chk(n)) for n in names)
 def roi(phase):
  pos=((8,8),(16,8),(24,8),(8,24),(16,24),(24,24),(1,1),(30,30))
  a,b=((90,12,78,255),(210,30,180,255)) if phase==2 else ((220,90,30,255),(30,180,210,255))
  rows.extend(("pixel",(phase,x,y,a if i<3 else b if i<6 else (0,255,0,255) if i==6 else (26,51,77,102))) for i,(x,y) in enumerate(pos))
 check("shaders","wrapper_closed","wrapper_open","wrapper_normalized","wrapper_list","wrapper_packed","wrapper_anim","wrapper_close",
       "manager_open","manager_bundle_lookup","manager_list","manager_missing","manager_raw_metadata")
 roi(0)
 check("manager_raw_gpu","manager_cache_hit","manager_active_lookup","manager_active_open_reject","manager_first_release","manager_unused_move",
       "manager_unused_open_reject","manager_reuse","manager_gpu_reuse","manager_retained_external","manager_deferred","manager_gpu_freed","manager_anim_metadata")
 roi(1);check("manager_anim0_gpu");roi(2);check("manager_anim1_gpu","manager_anim_deferred","manager_anim_freed","manager_direct_hw","manager_direct_hw_freed","manager_cleanup","shader_cleanup")
 rows.extend([("exact","KODI_GUI_MANAGER_RESULT checks=34 failure=0"),("exact","KODI_GUI_MANAGER_PASS")])
 return rows
def verify(log):
 actual=[l.split("[OSConsole] ",1)[1] for l in log.splitlines() if "[OSConsole] KODI_GUI_MANAGER_" in l]
 want=expected()
 if len(actual)!=61 or len(want)!=61:return False
 for line,(kind,ref) in zip(actual,want):
  if kind=="exact":
   if line!=ref:return False
  else:
   p,x,y,c=ref
   m=re.fullmatch(rf"KODI_GUI_MANAGER_PIXEL phase={p} xy={x},{y} got=(\d+),(\d+),(\d+),(\d+)",line)
   if not m or any(not 0<=a<=255 or abs(a-b)>3 for a,b in zip(map(int,m.groups()),c)):return False
 return True
def self_test():
 sample=[]
 for kind,ref in expected():
  if kind=="exact":sample.append(ref)
  else:
   p,x,y,c=ref;sample.append(f"KODI_GUI_MANAGER_PIXEL phase={p} xy={x},{y} got="+",".join(map(str,c)))
 def use(rows):return verify("\n".join("[OSConsole] "+row for row in rows))
 assert use(sample)
 for i in range(len(sample)):assert not use(sample[:i]+sample[i+1:]) and not use(sample[:i]+sample[i:i+1]+sample[i:])
 wrong=list(sample);i=next(i for i,v in enumerate(wrong) if "got=220,90,30,255" in v);wrong[i]=wrong[i].replace("220,90,30,255","0,0,0,0");assert not use(wrong)
 wrong=list(sample);i=next(i for i,v in enumerate(wrong) if "manager_cache_hit PASS" in v);wrong[i]=wrong[i].replace(" PASS"," FAIL");assert not use(wrong)
 print("KODI_GUI_MANAGER_ORACLE_SELF_TEST_PASS markers=61 roi=24 negative=124")
if __name__=="__main__":self_test()
