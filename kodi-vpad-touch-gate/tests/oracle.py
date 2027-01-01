#!/usr/bin/env python3
"""Oracolo indipendente dei campioni sintetici e diagnostica VPAD reale."""
import re,sys
CHECKS="idle_reject tap_down minor_move tap_up hold_before hold_invalid_no_action hold_exact hold_once_no_tap pan_begin pan_values pan_cont swipe_right pan_end_order swipe_left swipe_up swipe_down slow_pan_no_swipe backwards_rejected disconnect_abort release_required reconnect_tap no_window_query".split()
MARKERS=["KODI_VPAD_TOUCH_START provider=actual_original_recognizer"]+["KODI_VPAD_TOUCH_CHECK "+n+" PASS" for n in CHECKS]+["KODI_VPAD_TOUCH_RESULT checks=22 failure=0","KODI_VPAD_TOUCH_PASS"]
POLL=r"KODI_VPAD_TOUCH_NATIVE_POLL count=(-?\d+) error=(-?\d+) touched=([01]) calibration_called=([01]) calibrated_valid=([01]) xy=(\d+),(\d+) physical=NOT_VERIFIED"
RAW=r"KODI_VPAD_TOUCH_NATIVE_CALIBRATION synthetic_raw=2048,2048 got=(\d+),(\d+) validity=(\d+) touched=(\d+) valid=([01]) physical=NOT_VERIFIED"
def parse_native(poll,raw):
 p=re.fullmatch(POLL,poll);r=re.fullmatch(RAW,raw)
 if not p or not r:return None
 count,error,touched,called,valid,x,y=map(int,p.groups())
 if count not in (-1,0,1) or error not in (0,-1,-2,-4,-5) or any(not 0<=z<=65535 for z in (x,y)):return None
 if (count==1)!=(error==0) or (count!=1 and (touched or called or valid)):return None
 if (called and not touched) or (not called and (valid or x or y)) or (valid and not (x<854 and y<480)):return None
 rx,ry,rv,rt,okay=map(int,r.groups())
 if any(not 0<=z<=65535 for z in (rx,ry,rv,rt)) or bool(okay)!=(rv==0 and rt!=0 and rx<854 and ry<480):return None
 return dict(vpad_count=count,vpad_error=error,vpad_touched=bool(touched),physical_calibration_called=bool(called),physical_calibrated_valid=bool(valid),physical_xy=[x,y],synthetic_raw_calibrated_xy=[rx,ry],synthetic_raw_calibrated_valid=bool(okay),synthetic_raw_calibration_validity=rv,synthetic_raw_calibration_touched=rt,physical_gamepad_touch_verified=False)
def verify(log,guest=False):
 rows=[line.split("[OSConsole] ",1)[1] if guest else line for line in log.splitlines() if not guest or "[OSConsole] " in line]
 actual=[l for l in rows if l.startswith("KODI_VPAD_TOUCH_")]
 if not guest:return actual==MARKERS
 return len(actual)==27 and actual[:-4]+actual[-2:]==MARKERS and parse_native(actual[-4],actual[-3]) is not None
def self_test():
 host=list(MARKERS)
 def use(rows):return verify("\n".join(rows))
 assert len(MARKERS)==25 and use(host)
 for i in range(len(host)):assert not use(host[:i]+host[i+1:]) and not use(host[:i]+host[i:i+1]+host[i:])
 poll="KODI_VPAD_TOUCH_NATIVE_POLL count=1 error=0 touched=0 calibration_called=0 calibrated_valid=0 xy=0,0 physical=NOT_VERIFIED"
 raw="KODI_VPAD_TOUCH_NATIVE_CALIBRATION synthetic_raw=2048,2048 got=426,239 validity=0 touched=1 valid=1 physical=NOT_VERIFIED"
 guest=host[:-2]+[poll,raw]+host[-2:]
 def g(rows):return verify("\n".join("[OSConsole] "+l for l in rows),guest=True)
 assert g(guest)
 for i in range(len(guest)):assert not g(guest[:i]+guest[i+1:]) and not g(guest[:i]+guest[i:i+1]+guest[i:])
 for a,b in (("touched=0 calibration_called=0","touched=0 calibration_called=1"),("count=1 error=0","count=1 error=-1"),("validity=0 touched=1 valid=1","validity=0 touched=1 valid=0"),("got=426,239","got=900,239"),("physical=NOT_VERIFIED","physical=VERIFIED")):
  assert not g([l.replace(a,b) for l in guest])
 # Un campione fisico può mancare; la chiamata non prova un tocco.
 assert g([l.replace("count=1 error=0","count=0 error=-1").replace("got=426,239 validity=0 touched=1 valid=1","got=0,0 validity=0 touched=0 valid=0") for l in guest])
 print("KODI_VPAD_TOUCH_ORACLE_SELF_TEST_PASS host=25 guest=27 negative=109")
if __name__=="__main__":
 if len(sys.argv)==2 and sys.argv[1]=="--self-test":self_test()
 elif len(sys.argv)==2:
  if not verify(open(sys.argv[1]).read()):raise SystemExit("Oracolo host fallito")
  print("KODI_VPAD_TOUCH_ORACLE_HOST_PASS")
 else:raise SystemExit("Uso: oracle.py LOG | --self-test")
