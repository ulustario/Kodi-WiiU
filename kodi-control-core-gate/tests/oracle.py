#!/usr/bin/env python3
"""Oracolo del controllo base originale: navigazione, focus e puntatore sintetico."""
import re,sys
CHECKS="construction geometry unfocused_navigation focus_message focused_navigation focused_up focused_down focused_right next_previous handled_parent_false missing_parent_fallback show_info_dispatch action_preserve action_replace lost_focus geometry_move_resize wrong_control disable enable hidden visible hidden_focus_override constant_visibility constant_disable allocation_state free_state resize_invalidates hit_rect_override mouse_outside mouse_focus mouse_drag_preserved mouse_click_owner mouse_unfocus visibility_statistics clone_geometry_independent".split()
MARKERS=["KODI_CONTROL_CORE_START provider=actual_base_control"]+["KODI_CONTROL_CORE_CHECK "+n+" PASS" for n in CHECKS]+["KODI_CONTROL_CORE_RESULT checks=35 failure=0","KODI_CONTROL_CORE_PASS"]
ERROR="Control 51 in window 100 has been asked to focus, but it can't"
def verify(log,guest=False):
 rows=[line.split("[OSConsole] ",1)[1] if guest else line for line in log.splitlines() if not guest or "[OSConsole] " in line]
 markers=[i for i,l in enumerate(rows) if l.startswith("KODI_CONTROL_CORE_")]
 errors=[(i,l) for i,l in enumerate(rows) if "Control 51 in window 100 has been asked to focus" in l]
 return ([rows[i] for i in markers]==MARKERS and len(errors)==1 and
         bool(re.search(r"(?i:error) <general>: "+re.escape(ERROR)+r"$",errors[0][1])) and
         markers[MARKERS.index("KODI_CONTROL_CORE_CHECK wrong_control PASS")]<errors[0][0]<markers[MARKERS.index("KODI_CONTROL_CORE_CHECK disable PASS")])
def self_test():
 expected=list(MARKERS);i=expected.index("KODI_CONTROL_CORE_CHECK disable PASS")
 expected.insert(i,"ERROR <general>: "+ERROR)
 def use(rows):return verify("\n".join(rows))
 assert len(MARKERS)==38 and use(expected)
 for j in range(len(expected)):assert not use(expected[:j]+expected[j+1:]) and not use(expected[:j]+expected[j:j+1]+expected[j:])
 assert use([l.replace("ERROR <general>","error <general>") for l in expected])
 assert not use(expected[:i]+expected[i+1:i+2]+expected[i:i+1]+expected[i+2:])
 assert not use([l.replace("but it can't","but it can") for l in expected])
 print("KODI_CONTROL_CORE_ORACLE_SELF_TEST_PASS markers=38 logs=1 negative=80")
if __name__=="__main__":
 if len(sys.argv)==2 and sys.argv[1]=="--self-test":self_test()
 elif len(sys.argv)==2:
  if not verify(open(sys.argv[1]).read()):raise SystemExit("Oracolo host fallito")
  print("KODI_CONTROL_CORE_ORACLE_HOST_PASS")
 else:raise SystemExit("Uso: oracle.py LOG | --self-test")
