#!/usr/bin/env python3
"""Oracolo indipendente dei payload originali, non input fisico."""
import sys
CHECKS="translate_tap translate_longpress translate_pan translate_zoom translate_swipe_left translate_swipe_right translate_swipe_up translate_swipe_down empty_rejected unknown_rejected real_map pan_payload action_copy tap_payload mouse_click left_stick right_stick direction_positive trigger_scale trigger_full keyboard_payload key_copy_reset unicode_action message_identity message_i64 message_payload message_copy message_empty".split()
ERROR="Keymapping error: no such action 'fixture-unknown' defined"
MARKERS=["KODI_INPUT_ACTION_START provider=actual_original_events"]+["KODI_INPUT_ACTION_CHECK "+n+" PASS" for n in CHECKS]+["KODI_INPUT_ACTION_RESULT checks=28 failure=0 map=215","KODI_INPUT_ACTION_PASS"]
def verify(log,guest=False):
 rows=[line.split("[OSConsole] ",1)[1] if guest else line for line in log.splitlines() if not guest or "[OSConsole] " in line]
 if [l for l in rows if l.startswith("KODI_INPUT_ACTION_")]!=MARKERS:return False
 errors=[(i,l.split("<general>: ",1)[1]) for i,l in enumerate(rows) if "Keymapping error:" in l and ("ERROR <general>: " in l or "error <general>: " in l)]
 return len(errors)==1 and errors[0][1]==ERROR and rows.index("KODI_INPUT_ACTION_CHECK empty_rejected PASS")<errors[0][0]<rows.index("KODI_INPUT_ACTION_CHECK unknown_rejected PASS")
def self_test():
 sample=list(MARKERS);sample.insert(sample.index("KODI_INPUT_ACTION_CHECK unknown_rejected PASS"),"error <general>: "+ERROR)
 def use(rows):return verify("\n".join(rows))
 assert len(MARKERS)==31 and use(sample)
 for i in range(len(sample)):assert not use(sample[:i]+sample[i+1:]) and not use(sample[:i]+sample[i:i+1]+sample[i:])
 assert not use([l.replace("error <general>: ","warning <general>: ") for l in sample])
 wrong=list(sample);i=wrong.index("error <general>: "+ERROR);wrong.append(wrong.pop(i));assert not use(wrong)
 print("KODI_INPUT_ACTION_ORACLE_SELF_TEST_PASS markers=31 logs=1 negative=66")
if __name__=="__main__":
 if len(sys.argv)==2 and sys.argv[1]=="--self-test":self_test()
 elif len(sys.argv)==2:
  if not verify(open(sys.argv[1]).read()):raise SystemExit("Oracolo host fallito")
  print("KODI_INPUT_ACTION_ORACLE_HOST_PASS")
 else:raise SystemExit("Uso: oracle.py LOG | --self-test")
