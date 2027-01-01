#!/usr/bin/env python3
"""Oracoli rigorosi della geometria host e dell'immagine UI guest."""
import argparse,re
from pathlib import Path
HOST_CHECKS="projection_rect translated_rect transform_restore viewport_mapping_original fps_default process_real_region render_cached_transform render_context_restored position_dirty_union stationary_no_dirty move_resize_dirty hidden_no_process_render hidden_stationary visible_process_render".split()
HOST=["KODI_CONTROL_GRAPHICS_START provider=actual_context_projection"]+["KODI_CONTROL_GRAPHICS_CHECK "+x+" PASS" for x in HOST_CHECKS]+["KODI_CONTROL_GRAPHICS_RESULT checks=14 failure=0","KODI_CONTROL_GRAPHICS_PASS"]
EDGE=((31,13,7,255),(96,160,224,255),(220,90,30,255),(200,20,90,255),(50,210,110,255),(30,180,210,255))
BG=(26,51,77,102);GREEN=(0,255,0,255)
EXPECTED=["KODI_IMAGE_UI_START provider=actual_image_screen"]
def check(label):EXPECTED.append("KODI_IMAGE_UI_CHECK "+label+" PASS")
def pixel(phase,x,y,color):EXPECTED.append((phase,x,y,color))
def edge(phase):
 for row,y in enumerate((8,24)):
  for col,x in enumerate((8,16,24)):pixel(phase,x,y,EDGE[(1-row)*3+col])
 pixel(phase,1,1,BG);pixel(phase,30,30,BG)
def focus(phase,left):
 pixel(phase,2,16,GREEN if left else BG);pixel(phase,18,16,BG if left else GREEN)
for n in ("screen_init","initial_focus","screen_process","screen_render"):check(n)
for row,y in enumerate((9,23)):
 for col,x in enumerate((5,8,11)):pixel("screen-edge",x,y,EDGE[(1-row)*3+col])
check("screen_actual_image_pixels");focus("focus-initial",True);check("initial_focus_pixels")
check("original_image_fallback");edge("fallback");check("fallback_pixels")
pixel("hidden",16,16,BG);check("image_hidden_free");edge("resumed");check("image_visible_reallocate")
for n in ("image_filename_message","image_clone_independent","touch_right_tap"):check(n)
focus("focus-right",False);check("right_focus_render");check("original_swipe_left")
focus("focus-left",True);check("left_focus_render")
for n in ("original_right_navigation","original_left_navigation","touch_play_handoff"):check(n)
focus("focus-final",True);check("final_screen_render");EXPECTED.append("POLL");check("native_vpad_poll")
check("actual_texture_ids");check("screen_resource_cleanup")
EXPECTED+=["KODI_IMAGE_UI_RESULT checks=23 failure=0","KODI_IMAGE_UI_PASS"]
PIXEL=re.compile(r"KODI_IMAGE_UI_PIXEL phase=([^ ]+) xy=(\d+),(\d+) got=(\d+),(\d+),(\d+),(\d+)$")
POLL=re.compile(r"KODI_IMAGE_UI_NATIVE_POLL count=(-?\d+) error=(-?\d+) touched=([01]) calibration_called=([01]) valid=([01]) xy=(\d+),(\d+) physical=NOT_VERIFIED$")
def verify_host(log):return [l for l in log.splitlines() if l.startswith("KODI_CONTROL_GRAPHICS_")]==HOST
def verify(log,guest=False):
 rows=[l.split("[OSConsole] ",1)[1] if guest else l for l in log.splitlines() if not guest or "[OSConsole] " in l]
 actual=[l for l in rows if l.startswith("KODI_IMAGE_UI_")]
 if len(actual)!=len(EXPECTED):return False
 for line,want in zip(actual,EXPECTED):
  if want=="POLL":
   m=POLL.fullmatch(line)
   if not m:return False
   count,error,touched,called,valid,x,y=map(int,m.groups())
   if count not in (0,1) or not (0<=x<854 and 0<=y<480) or valid>called or called>touched:return False
  elif isinstance(want,tuple):
   m=PIXEL.fullmatch(line)
   if not m:return False
   phase,x,y,*c=m.groups()
   if (phase,int(x),int(y))!=want[:3] or any(abs(int(a)-b)>3 for a,b in zip(c,want[3])):return False
  elif line!=want:return False
 return True
def self_test():
 rows=["KODI_IMAGE_UI_NATIVE_POLL count=1 error=0 touched=0 calibration_called=0 valid=0 xy=0,0 physical=NOT_VERIFIED" if x=="POLL" else "KODI_IMAGE_UI_PIXEL phase=%s xy=%d,%d got=%d,%d,%d,%d"%(x[0],x[1],x[2],*x[3]) if isinstance(x,tuple) else x for x in EXPECTED]
 assert len(HOST)==17 and verify_host("\n".join(HOST))
 assert sum(isinstance(x,tuple) for x in EXPECTED)==31 and verify("\n".join(rows))
 for i in range(len(rows)):
  assert not verify("\n".join(rows[:i]+rows[i+1:]))
  assert not verify("\n".join(rows[:i]+rows[i:i+1]+rows[i:]))
 for i,x in enumerate(EXPECTED):
  if isinstance(x,tuple):
   bad=rows.copy();bad[i]=re.sub(r"got=\d+,\d+,\d+,\d+","got=999,999,999,999",bad[i]);assert not verify("\n".join(bad))
 assert not verify("\n".join(l.replace("physical=NOT_VERIFIED","physical=VERIFIED") for l in rows))
 print("KODI_IMAGE_UI_ORACLE_SELF_TEST_PASS checks=23 pixels=31 original_physical_not_verified")
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--host",type=Path);a=p.parse_args()
 if a.self_test:self_test()
 elif a.host:
  if not verify_host(a.host.read_text()):raise SystemExit("Oracolo geometria host fallito")
  print("KODI_CONTROL_GRAPHICS_ORACLE_HOST_PASS checks=14")
 else:p.error("specificare test")
