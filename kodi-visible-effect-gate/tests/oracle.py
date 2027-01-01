#!/usr/bin/env python3
"""Oracolo indipendente dei metodi programmatici, difetti upstream distinti."""
import sys
CHECKS="fade_start fade_half fade_end diffuse_mid diffuse_final animation_type animation_queued animation_delay animation_delay_last animation_active animation_half animation_copy animation_reverse_same animation_reverse_quarter animation_reverse_done animation_copy_independent animation_reset animation_apply animation_zero scroll_direction scroll_start scroll_middle scroll_done scroll_reverse scroll_stop scroll_zero_duration smooth_half smooth_resume_continuous smooth_resume_middle smooth_resume_done scroll_wrap scroll_wrap_done".split()
DEFECTS=["KODI_VISIBLE_KNOWN_DEFECT quad_midpoint_discontinuity ORIGINAL_REPRODUCED","KODI_VISIBLE_KNOWN_DEFECT quad_scroll_retarget_jump ORIGINAL_REPRODUCED"]
MARKERS=["KODI_VISIBLE_START provider=actual_programmatic_original"]+["KODI_VISIBLE_CHECK "+n+" PASS" for n in CHECKS]+DEFECTS+["KODI_VISIBLE_RESULT checks=32 failure=0 known_defects=2","KODI_VISIBLE_PASS"]
def verify(log,guest=False):
 rows=[line.split("[OSConsole] ",1)[1] if guest else line for line in log.splitlines() if not guest or "[OSConsole] " in line]
 return [l for l in rows if l.startswith("KODI_VISIBLE_")]==MARKERS
def self_test():
 def use(rows):return verify("\n".join(rows))
 assert len(MARKERS)==37 and use(MARKERS)
 for i in range(len(MARKERS)):assert not use(MARKERS[:i]+MARKERS[i+1:]) and not use(MARKERS[:i]+MARKERS[i:i+1]+MARKERS[i:])
 assert not use([l.replace("ORIGINAL_REPRODUCED","ORIGINAL_MISMATCH") for l in MARKERS])
 assert not use([l.replace("known_defects=2","known_defects=0") for l in MARKERS])
 print("KODI_VISIBLE_ORACLE_SELF_TEST_PASS markers=37 known_defects=2 negative=76")
if __name__=="__main__":
 if len(sys.argv)==2 and sys.argv[1]=="--self-test":self_test()
 elif len(sys.argv)==2:
  if not verify(open(sys.argv[1]).read()):raise SystemExit("Oracolo host fallito")
  print("KODI_VISIBLE_ORACLE_HOST_PASS")
 else:raise SystemExit("Uso: oracle.py LOG | --self-test")
