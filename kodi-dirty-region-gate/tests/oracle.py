#!/usr/bin/env python3
"""Oracolo host/guest testuale e sequenza logger originale."""
import sys
CHECKS="union_empty union_zero union_neg greedy_empty greedy_nested greedy_overlap greedy_below_threshold greedy_threshold greedy_above_threshold greedy_best_index greedy_negative age tracker_no_solver viewport_always viewport_on_change_empty tracker_ignores_zero viewport_on_change viewport_dynamic age_two_kept age_three_removed visualize_19 visualize_20 tracker_greedy tracker_union tracker_fallback".split()
LOGS=["Fill viewport always for solving rendering passes","Fill viewport on change for solving rendering passes","Cost reduction as algorithm for solving rendering passes","Union as algorithm for solving rendering passes","Fill viewport always for solving rendering passes"]
MARKERS=["KODI_DIRTY_START provider=actual_original_solvers"]+["KODI_DIRTY_CHECK "+n+" PASS" for n in CHECKS]+["KODI_DIRTY_RESULT checks=25 failure=0","KODI_DIRTY_PASS"]
def verify(log,guest=False):
 rows=[line.split("[OSConsole] ",1)[1] if guest else line for line in log.splitlines() if not guest or "[OSConsole] " in line]
 markers=[l for l in rows if l.startswith("KODI_DIRTY_")]
 if markers!=MARKERS:return False
 actual=[l.split("guilib: ",1)[1] for l in rows if "guilib: " in l and ("DEBUG <general>:" in l or "debug <general>:" in l)]
 if actual!=LOGS:return False
 # I log devono cadere tra le verifiche di selezione effettiva, non a fine test.
 log_indices=[i for i,l in enumerate(rows) if "guilib: " in l and ("DEBUG <general>:" in l or "debug <general>:" in l)]
 bounds=[("tracker_no_solver","viewport_always"),("viewport_always","viewport_on_change_empty"),("visualize_20","tracker_greedy"),("tracker_greedy","tracker_union"),("tracker_union","tracker_fallback")]
 return all(rows.index("KODI_DIRTY_CHECK "+before+" PASS")<i<rows.index("KODI_DIRTY_CHECK "+after+" PASS") for i,(before,after) in zip(log_indices,bounds))
def self_test():
 sample=list(MARKERS)
 for name,l in zip(("viewport_always","viewport_on_change_empty","tracker_greedy","tracker_union","tracker_fallback"),LOGS):
  sample.insert(sample.index("KODI_DIRTY_CHECK "+name+" PASS"),"debug <general>: guilib: "+l)
 def f(rows):return verify("\n".join(rows))
 assert f(sample)
 for i in range(len(sample)):assert not f(sample[:i]+sample[i+1:]) and not f(sample[:i]+sample[i:i+1]+sample[i:])
 wrong=list(sample);i=wrong.index("debug <general>: guilib: "+LOGS[0]);wrong.append(wrong.pop(i));assert not f(wrong)
 print("KODI_DIRTY_ORACLE_SELF_TEST_PASS markers=28 logs=5 negative=67")
if __name__=="__main__":
 if len(sys.argv)==2 and sys.argv[1]=="--self-test":self_test()
 elif len(sys.argv)==2:
  if not verify(open(sys.argv[1]).read()):raise SystemExit("Oracolo host fallito")
  print("KODI_DIRTY_ORACLE_HOST_PASS")
 else:raise SystemExit("Uso: oracle.py LOG | --self-test")
