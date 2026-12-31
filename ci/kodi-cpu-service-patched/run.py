#!/usr/bin/env python3
"""Gate servizio CPU Kodi originale e query WUT; provider Cemu sperimentale già verificato."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher

SOURCE="616591d9bd9f1d72b120f272ce8c34442fa57bb4"
RPX_SHA="f20971f96c6ac9bcc9f50a3199ed82ec8f6e281ed1b2606a5711aabb3eab90da"
RPX_BYTES=589830
PREFIX="KODI_WIIU_CPU_SERVICE_"
PASS=PREFIX+"PASS rc=0 (native core/clock, no CPU usage/temperature claim)"
FAIL=PREFIX+"FAIL rc=1 (native core/clock, no CPU usage/temperature claim)"
EXIT="The title terminated the process by calling coreinit.exit(0)"
NATIVE_RE=re.compile(r"^KODI_WIIU_CPU_SERVICE_NATIVE cores=(\d+) clock_hz=(\d+) current=(\d+) matching=1 conservative_features=0$")
EXPECTED=[
    PREFIX+"NATIVE cores=3 clock_hz=VALID current=VALID matching=1 conservative_features=0",
    PREFIX+"CORES valid_ids=1 invalid_rejected=1 usage_supported=0 unknown=-1 empty_usage=1",
    PREFIX+"LIFETIME register=1 retained=1 unregister=1 expired=1 recreate=1",
    PASS,
]
def classify(log):
    markers=[]; terminal=[]; exits=[]; observations=[]
    for i,line in enumerate(log.splitlines()):
        if "[OSConsole] " in line:
            value=line.split("[OSConsole] ",1)[1].strip()
            if value.startswith(PREFIX+"NATIVE "):
                m=NATIVE_RE.fullmatch(value)
                if m:
                    count,clock,current=map(int,m.groups())
                    observations.append(dict(cores=count,clock_hz=clock,current=current))
                    if count==3 and 0<clock<=0xffffffff and 0<=current<count:
                        markers.append(EXPECTED[0])
                    else:markers.append("INVALID_NATIVE_VALUES:"+value)
                else:markers.append("INVALID_NATIVE_FORMAT:"+value)
            elif value.startswith(PREFIX):
                markers.append(value)
                if value in (PASS,FAIL):
                    terminal.append((i,value))
        elif "The title terminated the process by calling coreinit.exit(" in line:
            exits.append((i,line.strip()))
    result=dict(markers=markers,observations=observations,terminal=None,status="NO_GUEST_TERMINAL",guest_exit=[l for _,l in exits])
    if not terminal:
        if exits:
            result.update(status="GUEST_PREMATURE_EXIT",terminal="FAIL")
    elif len(terminal)!=1 or terminal[0][1]!=PASS:
        result.update(status="GUEST_FAIL_OR_AMBIGUOUS",terminal="FAIL")
    elif markers!=EXPECTED:
        result.update(status="GUEST_ORACLE_MISMATCH",terminal="FAIL")
    elif not exits:
        result["status"]="WAITING_FOR_GUEST_EXIT"
    elif len(exits)!=1 or exits[0][0]<terminal[0][0] or not exits[0][1].endswith(EXIT):
        result.update(status="GUEST_EXIT_MISMATCH",terminal="FAIL")
    else:
        result.update(status="GUEST_CPU_SERVICE_PASS",terminal="PASS")
    return result
def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-cpu-service-gate.rpx"
    data=p.read_bytes()
    if len(data)!=RPX_BYTES or data[:6]!=b"\x7fELF\x01\x02" or data[16:20]!=b"\xfe\x01\x00\x14":
        raise ValueError("RPX non corrispondente a formato/dimensione fissati")
    if hashlib.sha256(data).hexdigest()!=RPX_SHA:
        raise ValueError("RPX SHA256 diverso dal pin esterno")
    if (artifact/"source-commit.txt").read_text().splitlines()!=[SOURCE]:
        raise ValueError("Commit sorgente diverso dal pin esterno")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:
        raise ValueError("Manifest RPX incoerente")
    return p
def self_test():
    values=EXPECTED
    assert len(values)==4
    def raw(value):
        if value==EXPECTED[0]:return PREFIX+"NATIVE cores=3 clock_hz=1243125000 current=1 matching=1 conservative_features=0"
        return value
    def log(lines,exit_line=EXIT):
        return "\n".join("[12:00:00] [OSConsole] "+raw(l) for l in lines)+"\n"+exit_line
    assert classify(log(values))["status"]=="GUEST_CPU_SERVICE_PASS"
    assert classify(log(values,""))["status"]=="WAITING_FOR_GUEST_EXIT"
    assert classify(log(values,EXIT.replace("(0)","(1)")))["status"]=="GUEST_EXIT_MISMATCH"
    for i in range(len(values)):
        assert classify(log(values[:i]+values[i+1:]))["status"]!="GUEST_CPU_SERVICE_PASS"
        assert classify(log(values[:i]+[values[i]]+values[i:]))["status"]!="GUEST_CPU_SERVICE_PASS"
    for a,b in (("cores=3","cores=4"),("clock_hz=1243125000","clock_hz=0"),("current=1","current=3"),("matching=1","matching=0"),("conservative_features=0","conservative_features=1"),("usage_supported=0","usage_supported=1"),("expired=1","expired=0")):
        assert classify(log(values).replace(a,b))["status"]!="GUEST_CPU_SERVICE_PASS"
    assert classify(log(values[:-1]+[FAIL]))["status"]!="GUEST_CPU_SERVICE_PASS"
    assert classify("\n".join(values)+"\n"+EXIT)["status"]!="GUEST_CPU_SERVICE_PASS"
    print("KODI_WIIU_CPU_SERVICE_CLASSIFIER_HOST_TEST_PASS (solo classificatore)")
def run(a):
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError("Pin esterno provider non corrispondente")
    rpx=verify_artifact(a.artifact.resolve())
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps(dict(cemu_sha256=a.cemu_sha,
        manifest_sha256=a.manifest_sha,rpx_sha256=RPX_SHA,source=SOURCE,mode=a.mode),indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,lambda log:bool(classify(log)["terminal"]))
    log=outcome["log"]
    result=classify(log)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:"[OSConsole] KODI_" in line)
    trap=[l for l in log.splitlines() if "CEMU_PPC_TRAP_TAKEN HLE" in l]
    reason=outcome["harness_reason"];stopped=outcome["host_stopped_by_harness"];rc=outcome["host_process_rc"]
    result.update(mode=a.mode,mode_verified=mode_ok,trap_diagnostics=trap,
        harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,
        rpx_sha256=RPX_SHA,cemu_sha256=outcome["cemu_sha256"],
        manifest_sha256=outcome["manifest_sha256"],source=SOURCE)
    if result["status"]=="GUEST_CPU_SERVICE_PASS" and (not mode_ok or trap or reason=="LOG_LIMIT" or (not stopped and rc!=0)):
        result.update(status="GUEST_PASS_INVALID_PROVIDER_EVIDENCE",terminal="FAIL")
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["status"]=="GUEST_CPU_SERVICE_PASS"
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--package",type=Path);p.add_argument("--artifact",type=Path)
    p.add_argument("--cemu-sha");p.add_argument("--manifest-sha")
    p.add_argument("--mode",choices=["jit","interp"]);p.add_argument("--output",type=Path)
    p.add_argument("--seconds",type=int,choices=range(30,601))
    a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.cemu_sha,a.manifest_sha,a.mode,a.output,a.seconds)):
        p.error("specificare tutti i pin e directory")
    raise SystemExit(0 if run(a) else 1)
if __name__=="__main__":
    main()
