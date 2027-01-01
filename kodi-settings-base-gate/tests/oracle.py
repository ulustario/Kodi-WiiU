#!/usr/bin/env python3
"""Oracolo host: ciclo di vita CSettingsBase autentico."""
import argparse
import re
from pathlib import Path
PREFIX="KODI_WIIU_SETTINGS_BASE_"
EXPECTED=[
PREFIX+"INIT hooks=10 reinit_rejected=1 defaults=5 sections=1 empty_rejected=1",
PREFIX+"LOAD wrong_root_rejected=1 values=5 handlers=1 hidden_no_event=1 hidden_only=1 loaded=1 second_rejected=1",
PREFIX+"VALUES bool=1 int=1 number=1 string=1 list=1 invalid_rejected=1 callbacks=10",
PREFIX+"SAVE fixture_real_serializer=1 parsed=1 values=5 escaped=1 charset_path_unlinked=1",
PREFIX+"LIFETIME default=1 all_defaults=1 unload=1 uninit_hooks=5 clear=1 expired=1 idempotent=1",
PREFIX+"PASS rc=0 (original bounded lifecycle)"
]
LOG=re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3} T:\s*\d+\s+([A-Za-z]+) <([^>]+)>: (.*)$")
def classify(text):
    got=[]
    for line in text.splitlines():
        if line.startswith(PREFIX):got.append(line)
        else:
            m=LOG.fullmatch(line)
            if m and m.group(1).lower() in ("error","critical","fatal"):got.append(m.group(1).lower()+"<"+m.group(2)+">:"+m.group(3))
    return got==EXPECTED,got
def self_test():
    def log(lines):return "\n".join(lines)
    assert classify(log(EXPECTED))[0]
    for i in range(len(EXPECTED)):
        assert not classify(log(EXPECTED[:i]+EXPECTED[i+1:]))[0]
        assert not classify(log(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))[0]
    print(PREFIX+"ORACLE_SELF_TEST_PASS")
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
    if a.self_test:self_test();return
    if not a.log:p.error("log host richiesto")
    ok,got=classify(a.log.read_text(errors="replace"))
    if not ok:raise SystemExit("Oracolo settings base non corrispondente: "+repr(got))
    print(PREFIX+"HOST_ORACLE_PASS")
if __name__=="__main__":main()
