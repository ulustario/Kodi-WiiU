#!/usr/bin/env python3
"""Oracolo originale routing GUIAction, senza servizi applicativi fittizi."""
import sys
CHECKS="empty navigation_initial zero_noop navigation_replace conditional_metadata execute_filters enabled_exec threaded_messages first_conditional_nav fallback_nav preserve_conditional_nav conditional_priority condition_true condition_false signed_integer_navigation snapshot_during_dispatch metadata_set copy_independence condition_context".split()
MARKERS=["KODI_GUI_ACTION_START provider=actual_original_navigation"]+["KODI_GUI_ACTION_CHECK "+n+" PASS" for n in CHECKS]+["KODI_GUI_ACTION_RESULT checks=19 failure=0","KODI_GUI_ACTION_PASS"]
def verify(log,guest=False):
 rows=[line.split("[OSConsole] ",1)[1] if guest else line for line in log.splitlines() if not guest or "[OSConsole] " in line]
 return [l for l in rows if l.startswith("KODI_GUI_ACTION_")]==MARKERS
def self_test():
 def use(rows):return verify("\n".join(rows))
 assert len(MARKERS)==22 and use(MARKERS)
 for i in range(len(MARKERS)):assert not use(MARKERS[:i]+MARKERS[i+1:]) and not use(MARKERS[:i]+MARKERS[i:i+1]+MARKERS[i:])
 assert not use([l.replace("snapshot_during_dispatch PASS","snapshot_during_dispatch FAIL") for l in MARKERS])
 print("KODI_GUI_ACTION_ORACLE_SELF_TEST_PASS markers=22 negative=45")
if __name__=="__main__":
 if len(sys.argv)==2 and sys.argv[1]=="--self-test":self_test()
 elif len(sys.argv)==2:
  if not verify(open(sys.argv[1]).read()):raise SystemExit("Oracolo host fallito")
  print("KODI_GUI_ACTION_ORACLE_HOST_PASS")
 else:raise SystemExit("Uso: oracle.py LOG | --self-test")
