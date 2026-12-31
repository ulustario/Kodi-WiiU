#!/usr/bin/env python3
"""Gate SysMem/Pool/Manager originali; provider Cemu sperimentale già verificato."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher

SOURCE="34978e46f88af51bf7fcb2b6345ad3dd2f5413ec"
RPX_SHA="d63294faf474120dc4bd355103d612f88a953c4429498439d38b61def01a5150"
RPX_BYTES=609072
PREFIX="KODI_WIIU_BUFFER_MANAGER_"
PASS=PREFIX+"PASS rc=0 (original SysMem/Pool/Manager)"
FAIL=PREFIX+"FAIL rc=1 (original SysMem/Pool/Manager)"
EXIT="The title terminated the process by calling coreinit.exit(0)"
LOG_RE=re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3} T:\s*\d+\s+([A-Za-z]+) <general>: (SetPixelFormat: .*)$")
EXPECTED=[
    PREFIX+"I420 layout=1 pixels=1 padding=1 compat=1 bytes=1440",
    "error<general>:SetPixelFormat: Pixel format not valid.",
    PREFIX+"BAD_FORMAT retained=1",
    PREFIX+"REUSE retained=1 no_alias=1 same_id=1 pool_out_unchanged=1",
    PREFIX+"DISCARD deferred=1 last_return=1 recreate=1 immediate_empty=1",
    PREFIX+"YUV10 layout=1 byte_copy=1 padding=1 offsets=1 bytes=2688",
    PREFIX+"NV12 layout=1 pixels=1 padding=1 separate=1 bytes=1440",
    PREFIX+"REGISTER preferred=1 release_all=1 empty_expired=1 held_expired=1",
    PASS,
]
def classify(log):
    markers=[]; terminal=[]; exits=[]
    for i,line in enumerate(log.splitlines()):
        if "[OSConsole] " in line:
            value=line.split("[OSConsole] ",1)[1].strip()
            if value.startswith(PREFIX):
                markers.append(value)
                if value in (PASS,FAIL):
                    terminal.append((i,value))
            elif "SetPixelFormat:" in value:
                m=LOG_RE.fullmatch(value)
                if m:
                    level,payload=m.groups()
                    markers.append(level.lower()+"<general>:"+payload)
                else:
                    markers.append("INVALID_FORMAT:"+value)
        elif "The title terminated the process by calling coreinit.exit(" in line:
            exits.append((i,line.strip()))
    result=dict(markers=markers,terminal=None,status="NO_GUEST_TERMINAL",guest_exit=[l for _,l in exits])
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
        result.update(status="GUEST_BUFFER_MANAGER_PASS",terminal="PASS")
    return result
def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-buffer-manager-gate.rpx"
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
    assert len(values)==9
    def raw(value):
        if value.startswith("error<general>:"):
            return "2026-01-01 12:00:00.001 T:12345   error <general>: "+value.split(">:",1)[1]
        return value
    def log(lines,exit_line=EXIT):
        return "\n".join("[12:00:00] [OSConsole] "+raw(l) for l in lines)+"\n"+exit_line
    assert classify(log(values))["status"]=="GUEST_BUFFER_MANAGER_PASS"
    assert classify(log(values,""))["status"]=="WAITING_FOR_GUEST_EXIT"
    assert classify(log(values,EXIT.replace("(0)","(1)")))["status"]=="GUEST_EXIT_MISMATCH"
    for i in range(len(values)):
        assert classify(log(values[:i]+values[i+1:]))["status"]!="GUEST_BUFFER_MANAGER_PASS"
        assert classify(log(values[:i]+[values[i]]+values[i:]))["status"]!="GUEST_BUFFER_MANAGER_PASS"
    for a,b in (("pixels=1","pixels=0"),("padding=1","padding=0"),("no_alias=1","no_alias=0"),("last_return=1","last_return=0"),("held_expired=1","held_expired=0"),("byte_copy=1","byte_copy=0"),("pool_out_unchanged=1","pool_out_unchanged=0"),("error <general>","warning <general>")):
        assert classify(log(values).replace(a,b))["status"]!="GUEST_BUFFER_MANAGER_PASS"
    assert classify(log(values[:-1]+[FAIL]))["status"]!="GUEST_BUFFER_MANAGER_PASS"
    assert classify("\n".join(values)+"\n"+EXIT)["status"]!="GUEST_BUFFER_MANAGER_PASS"
    print("KODI_WIIU_BUFFER_MANAGER_CLASSIFIER_HOST_TEST_PASS (solo classificatore)")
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
    if result["status"]=="GUEST_BUFFER_MANAGER_PASS" and (not mode_ok or trap or reason=="LOG_LIMIT" or (not stopped and rc!=0)):
        result.update(status="GUEST_PASS_INVALID_PROVIDER_EVIDENCE",terminal="FAIL")
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["status"]=="GUEST_BUFFER_MANAGER_PASS"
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
