#!/usr/bin/env python3
"""Oracolo touch→keymap XML→azione originale, non app/window manager."""
import sys
CHECKS="global_xml global_fallback two_fingers pointer_zero_original direction_xml home_xml home_override merge_xml merge_preserves missing_window_global live_tv_xml live_tv_virtual_fallback live_preview_virtual radio_preview_virtual dvd_virtual seek_virtual normal_virtual addon_xml addon_fallback invalid_xml_rejected unknown_named_xml unknown_mapping_absent route_tap route_pan route_begin_passthrough route_abort_passthrough route_end_passthrough route_unmapped recognizer_route_tap recognizer_route_swipe clear".split()
ERRORS=["TranslateTouchCommand: Can't find touch command unknown","Keymapping error: no such action 'fixture-unknown' defined"]
MARKERS=["KODI_TOUCH_KEYMAP_START provider=actual_original_keymap_route"]+["KODI_TOUCH_KEYMAP_CHECK "+n+" PASS" for n in CHECKS]+["KODI_TOUCH_KEYMAP_RESULT checks=31 failure=0","KODI_TOUCH_KEYMAP_PASS"]
def verify(log,guest=False):
 rows=[line.split("[OSConsole] ",1)[1] if guest else line for line in log.splitlines() if not guest or "[OSConsole] " in line]
 if [l for l in rows if l.startswith("KODI_TOUCH_KEYMAP_")]!=MARKERS:return False
 errors=[(i,l.split("<general>: ",1)[1]) for i,l in enumerate(rows) if ("TranslateTouchCommand:" in l or "Keymapping error:" in l) and ("ERROR <general>: " in l or "error <general>: " in l)]
 return [e[1] for e in errors]==ERRORS and rows.index("KODI_TOUCH_KEYMAP_CHECK invalid_xml_rejected PASS")<errors[0][0]<errors[1][0]<rows.index("KODI_TOUCH_KEYMAP_CHECK unknown_named_xml PASS")
def self_test():
 sample=list(MARKERS);i=sample.index("KODI_TOUCH_KEYMAP_CHECK unknown_named_xml PASS");sample[i:i]=["error <general>: "+l for l in ERRORS]
 def use(rows):return verify("\n".join(rows))
 assert len(MARKERS)==34 and use(sample)
 for i in range(len(sample)):assert not use(sample[:i]+sample[i+1:]) and not use(sample[:i]+sample[i:i+1]+sample[i:])
 assert not use([l.replace("error <general>: ","warning <general>: ") for l in sample])
 wrong=list(sample);i=wrong.index("error <general>: "+ERRORS[0]);wrong.append(wrong.pop(i));assert not use(wrong)
 print("KODI_TOUCH_KEYMAP_ORACLE_SELF_TEST_PASS markers=34 logs=2 negative=74")
if __name__=="__main__":
 if len(sys.argv)==2 and sys.argv[1]=="--self-test":self_test()
 elif len(sys.argv)==2:
  if not verify(open(sys.argv[1]).read()):raise SystemExit("Oracolo host fallito")
  print("KODI_TOUCH_KEYMAP_ORACLE_HOST_PASS")
 else:raise SystemExit("Uso: oracle.py LOG | --self-test")
