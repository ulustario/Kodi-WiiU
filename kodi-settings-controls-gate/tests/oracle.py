#!/usr/bin/env python3
"""Oracolo host puro per controlli/settings originali e serializzazione XML."""
import argparse
import re
from pathlib import Path
PREFIX="KODI_WIIU_SETTINGS_CONTROLS_"
E1='error<ISettingControl>:error reading "format" attribute of <control>'
E2='error<ISettingControl>:error reading "delayed" attribute of <control>'
EXPECTED=[
PREFIX+"CREATE types=10 casefold=1 unsupported=1",
PREFIX+"METADATA edit=1 slider=1 range=1 button=1 list=1 title=1",
E1,E2,
PREFIX+"NEGATIVE invalid_format=1 invalid_delayed=1",
PREFIX+"MANAGER visible=4 original_list=2 variant=1",
PREFIX+"LIST accepted=3 min_rejected=1 type_rejected=1 range_rejected=1 unchanged=1",
PREFIX+"SAVE veto=1 handler_before=2 handler_after=1 values=3 default_attr=1 action_omitted=1 escaped=1",
PREFIX+"ROUNDTRIP parsed=1 values=3 list=1 escaped=1",
PREFIX+"PASS rc=0 (original controls/list/XML serializer)"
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
    def raw(x):
        if x.startswith("error<"):
            level,payload=x.split(">:",1)
            return "2027-01-01 00:00:00.001 T:12 ERROR <"+level.split("<",1)[1]+">: "+payload
        return x
    def log(lines):return "\n".join(raw(x) for x in lines)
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
    if not ok:raise SystemExit("Oracolo controls non corrispondente: "+repr(got))
    print(PREFIX+"HOST_ORACLE_PASS")
if __name__=="__main__":main()
