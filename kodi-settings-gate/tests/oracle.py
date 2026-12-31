#!/usr/bin/env python3
"""Oracolo host/guest dei marker settings e del rifiuto UUID reale del logger."""
import argparse
import re
from pathlib import Path
PREFIX="KODI_WIIU_SETTINGS_"
FAIL=PREFIX+"FAIL rc=1 (original generic settings-lib, diagnostic UUID guard)"
PASS=PREFIX+"PASS rc=0 (original generic settings-lib, diagnostic UUID guard)"
ERROR="error<CSettingsManager>:settings reference requires UUID provider; diagnostic gate rejected"
EXPECTED=[
    PREFIX+"XML tinyxml1=1 tinyxml2=1 bool=1 integer=42 number=1.5 urlencode=1 entity=1 malformed_rejected=1",
    PREFIX+"SHARED read2=1 exclusive_rejected=1 writer_waited=1 last_reader_wakeup=1 joined=1 reuse=1",
    ERROR,
    PREFIX+"REFERENCE rejected=1 no_partial_state=1 no_uuid=1",
    PREFIX+"DEFAULTS bool=1 integer=4 number=1.5 string_decoded=1 internal=1",
    PREFIX+"LOAD veto=1 loaded=4 handler_before=2 handler_after=1 values=1 no_change_callbacks=1",
    PREFIX+"VETO accepted=1 veto=1 rollback=1 range_rejected=1 wrong_type_rejected=1 missing_rejected=1 exact_callbacks=4",
    PREFIX+"VALUES bool=1 string=1 empty_rejected=1 number=2.5 range_rejected=1 exact_callbacks=10",
    PREFIX+"LIFETIME unregister=1 unload=1 defaults_restored=1 clear=1 expired=1",
    PASS
]
LOG=re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3} T:\s*\d+\s+([A-Za-z]+) <([^>]+)>: (.*)$")
def classify(text,guest=False):
    markers=[];exits=[];terminal=[]
    for i,line in enumerate(text.splitlines()):
        if guest:
            if "The title terminated the process by calling coreinit.exit(" in line:exits.append((i,line))
            if "[OSConsole] " not in line:continue
            v=line.split("[OSConsole] ",1)[1].strip()
        else:v=line.strip()
        if v.startswith(PREFIX):
            markers.append(v)
            if v in (PASS,FAIL):terminal.append((i,v))
        else:
            m=LOG.fullmatch(v)
            if m and m.group(1).lower() in ("error","critical","fatal"):
                markers.append(m.group(1).lower()+"<"+m.group(2)+">:"+m.group(3))
    ok=markers==EXPECTED and len(terminal)==1 and terminal[0][1]==PASS
    if guest:
        ok=ok and len(exits)==1 and exits[0][0]>terminal[0][0] and exits[0][1].endswith("coreinit.exit(0)")
    return {"ok":ok,"markers":markers,"guest_exit":[x[1] for x in exits]}
def self_test():
    assert len(EXPECTED)==10
    def raw(x):
        if x==ERROR:return "2026-01-01 12:00:00.001 T:12345   error <CSettingsManager>: settings reference requires UUID provider; diagnostic gate rejected"
        return x
    def log(lines,guest=False):
        q="\n".join(("[OSConsole] " if guest else "")+raw(x) for x in lines)
        return q+("\nThe title terminated the process by calling coreinit.exit(0)" if guest else "")
    assert classify(log(EXPECTED))["ok"]
    assert classify(log(EXPECTED,True),True)["ok"]
    for i in range(len(EXPECTED)):
        assert not classify(log(EXPECTED[:i]+EXPECTED[i+1:]))["ok"]
        assert not classify(log(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))["ok"]
    for a,b in (("range_rejected=1","range_rejected=0"),("rollback=1","rollback=0"),("no_uuid=1","no_uuid=0"),
                ("exact_callbacks=4","exact_callbacks=5"),("error <CSettingsManager>","warning <CSettingsManager>")):
        assert not classify(log(EXPECTED).replace(a,b))["ok"]
    assert not classify(log(EXPECTED,True).replace("exit(0)","exit(1)"),True)["ok"]
    print("KODI_WIIU_SETTINGS_ORACLE_SELF_TEST_PASS")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("log",type=Path,nargs="?")
    a=p.parse_args()
    if a.self_test:self_test();return
    if not a.log:p.error("log host richiesto")
    r=classify(a.log.read_text(errors="replace"))
    if not r["ok"]:raise SystemExit("Oracolo settings non corrispondente: "+repr(r))
    print("KODI_WIIU_SETTINGS_HOST_ORACLE_PASS")
if __name__=="__main__":
    main()
