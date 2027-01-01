#!/usr/bin/env python3
"""Oracolo originale etichette immagine, con errori CLog autentici in ordine."""
import re,sys
CHECKS="constant_filename constant_fallback numeric_replacement literal_replacement literal_reset_fallback missing_keyword nested_keyword inplace_multiple malformed_first malformed_after_valid ordered_special_replacement parse_context prefix_postfix cached_same_value dynamic_refresh empty_dynamic_portion dynamic_value dynamic_empty_fallback image_preferred image_label_fallback escape_label variable_register unknown_variable malformed_label".split()
MARKERS=["KODI_IMAGE_LABEL_START provider=actual_original_label"]+["KODI_IMAGE_LABEL_CHECK "+n+" PASS" for n in CHECKS]+["KODI_IMAGE_LABEL_RESULT checks=24 failure=0","KODI_IMAGE_LABEL_PASS"]
DIAGNOSTICS=[
 ("malformed_first","error","Error parsing value - missing ']' in \"$FIXTURE[unclosed\""),
 ("malformed_after_valid","error","Error parsing value - missing ']' in \"$FIXTURE[a]/$FIXTURE[unclosed\""),
 ("unknown_variable","warning","Label Formatting: $VAR[missing] is not defined"),
 ("malformed_label","error","Error parsing label - missing ']' in \"A$INFO[fixture.label\""),
]
def verify(log,guest=False):
 rows=[line.split("[OSConsole] ",1)[1] if guest else line for line in log.splitlines() if not guest or "[OSConsole] " in line]
 markers=[i for i,l in enumerate(rows) if l.startswith("KODI_IMAGE_LABEL_")]
 diagnostics=[i for i,l in enumerate(rows) if "Error parsing value - missing" in l or "Label Formatting:" in l or "Error parsing label - missing" in l]
 if [rows[i] for i in markers]!=MARKERS or len(diagnostics)!=len(DIAGNOSTICS):return False
 ForPairs=zip(diagnostics,DIAGNOSTICS)
 for i,(before,level,message) in ForPairs:
  pos=MARKERS.index("KODI_IMAGE_LABEL_CHECK "+before+" PASS")
  if not (markers[pos-1]<i<markers[pos] and re.search(r"(?i:"+level+r") <general>: "+re.escape(message)+r"$",rows[i])):return False
 return True
def self_test():
 expected=list(MARKERS)
 for before,level,msg in DIAGNOSTICS:expected.insert(expected.index("KODI_IMAGE_LABEL_CHECK "+before+" PASS"),level.upper()+" <general>: "+msg)
 def test(ls):return verify("\n".join(ls))
 assert len(MARKERS)==27 and len(expected)==31 and test(expected)
 for j in range(len(expected)):assert not test(expected[:j]+expected[j+1:]) and not test(expected[:j]+expected[j:j+1]+expected[j:])
 for before,level,msg in DIAGNOSTICS:
  n=expected.index("KODI_IMAGE_LABEL_CHECK "+before+" PASS")
  assert not test(expected[:n-1]+[expected[n],expected[n-1]]+expected[n+1:])
  assert not test([l.replace(msg,msg+" changed") for l in expected])
 assert test([l.replace("ERROR <general>:","error <general>:").replace("WARNING <general>:","warning <general>:") for l in expected])
 print("KODI_IMAGE_LABEL_ORACLE_SELF_TEST_PASS markers=27 logs=4 negative=70")
if __name__=="__main__":
 if len(sys.argv)==2 and sys.argv[1]=="--self-test":self_test()
 elif len(sys.argv)==2:
  if not verify(open(sys.argv[1]).read()):raise SystemExit("Oracolo host fallito")
  print("KODI_IMAGE_LABEL_ORACLE_HOST_PASS")
 else:raise SystemExit("Uso: oracle.py LOG | --self-test")
