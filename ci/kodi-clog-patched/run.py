#!/usr/bin/env python3
"""Core CLog originale e vero lifetime broker, provider Cemu sperimentale."""
import argparse
import hashlib
import json
import importlib.util
import re
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher

SOURCE="fcc9727ee790a3ca49f53e1ce1f0b3d11fa8afbb"
RPX_SHA="a0677a3ee756741851ba5e38cc440d0156c08c8799f763c45a1d3df2b428f25f"
RPX_BYTES=605493
PRIOR_BLOB="b44f879d5d847c8341bd8bb99b8670b85cb71e8b"
PREFIX="KODI_WIIU_CLOG_"
PASS=PREFIX+"PASS rc=0 (bounded original CLog, actual ServiceBroker logging lifetime)"
FAIL=PREFIX+"FAIL rc=1 (bounded original CLog, actual ServiceBroker logging lifetime)"

def load_previous():
    path=CI/"kodi-platform-log-patched/run.py"
    data=path.read_bytes()
    if hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=PRIOR_BLOB:
        raise ValueError("Oracolo IPlatformLog precedente non corrispondente")
    spec=importlib.util.spec_from_file_location("platform_log_previous",path)
    gate=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    return gate
previous=load_previous()
EXIT=previous.EXIT
CONTINUATION=" "*51+"second"
PAYLOAD_RE=re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3} T:\s*\d+\s+([A-Za-z]+) <([^>]+)>: (KODI_CLOG_NATIVE_.*)$")
NEW=[
    PREFIX+"BEGIN broker_before=0 broker_live=1 original_general=1",
    "info<general>:KODI_CLOG_NATIVE_FORMAT fmt=42 hex=002a percent=100%",
    "warning<general>:KODI_CLOG_NATIVE_MULTI first",
    CONTINUATION,
    "info<general>:KODI_CLOG_NATIVE_LONG head="+"x"*1200+" tail=end",
    "warning<general>:KODI_CLOG_NATIVE_NORMAL visible=1",
    "error<general>:KODI_CLOG_NATIVE_WORKER id=7",
    "info<wiiu-clog-extra>:KODI_CLOG_NATIVE_NAMED value=11",
    PREFIX+"ORACLE payloads=6 multiline_spaces=51 long_payload=1200 observer_full=1 string_replace=1 levels=1 invalid_level=1 component_suppressed=1 worker_joined=1",
    "info<general>:KODI_CLOG_NATIVE_RECREATE ok=1",
    PREFIX+"LIFETIME named_expired=1 general_expired=1 recreate=1 final_expired=1 broker_down=1",
    PASS,
]
EXPECTED=previous.EXPECTED+NEW

def classify(log):
    legacy=previous.classify(log)
    markers=[]; terminal=[]; exits=[]
    for i,line in enumerate(log.splitlines()):
        if "[OSConsole] " in line:
            value=line.split("[OSConsole] ",1)[1]
            if value.strip().startswith((PREFIX,previous.PREFIX)) or "|wiiu-native|" in value or "hidden-debug" in value or "hidden-critical" in value:
                markers.append(value.strip())
                if value.strip() in (PASS,FAIL):
                    terminal.append((i,value.strip()))
            elif "KODI_CLOG_NATIVE_" in value:
                m=PAYLOAD_RE.fullmatch(value.rstrip())
                if m:
                    level,name,payload=m.groups()
                    markers.append(level.lower()+"<"+name+">:"+payload)
                else:
                    markers.append("INVALID_FORMAT:"+value)
            elif value==CONTINUATION or value.strip()=="second":
                markers.append(value)
        elif line==CONTINUATION:
            markers.append(line)
        elif "The title terminated the process by calling coreinit.exit(" in line:
            exits.append((i,line.strip()))
    result=dict(markers=markers,terminal=None,status="NO_GUEST_TERMINAL",legacy=legacy,guest_exit=[l for _,l in exits])
    if not terminal:
        if exits or legacy["terminal"]=="FAIL":
            result.update(status="GUEST_PREMATURE_EXIT_OR_LEGACY_FAIL",terminal="FAIL")
    elif len(terminal)!=1 or terminal[0][1]!=PASS:
        result.update(status="GUEST_FAIL_OR_AMBIGUOUS",terminal="FAIL")
    elif markers!=EXPECTED:
        result.update(status="GUEST_ORACLE_MISMATCH",terminal="FAIL")
    elif not exits:
        result["status"]="WAITING_FOR_GUEST_EXIT"
    elif len(exits)!=1 or exits[0][0]<terminal[0][0] or not exits[0][1].endswith(EXIT):
        result.update(status="GUEST_EXIT_MISMATCH",terminal="FAIL")
    elif legacy["status"]!="GUEST_PLATFORM_LOG_PASS":
        result.update(status="LEGACY_ORACLE_FAILED",terminal="FAIL")
    else:
        result.update(status="GUEST_CLOG_PASS",terminal="PASS",platform_lines=8,clog_lines=12)
    return result
def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-clog-gate.rpx"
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
    assert len(EXPECTED)==20
    def raw(value):
        if "<" in value and ">:KODI_CLOG_NATIVE_" in value:
            level,tail=value.split("<",1)
            name,payload=tail.split(">:",1)
            return "2026-01-01 12:00:00.001 T:12345 "+level.rjust(7)+" <"+name+">: "+payload
        return value
    def log(values,exit_line=EXIT):
        return "\n".join("[12:00:00] [OSConsole] "+raw(v) for v in values)+"\n"+exit_line
    assert classify(log(EXPECTED))["status"]=="GUEST_CLOG_PASS"
    assert classify(log(EXPECTED,""))["status"]=="WAITING_FOR_GUEST_EXIT"
    assert classify(log(EXPECTED,EXIT.replace("(0)","(1)")))["status"]=="GUEST_EXIT_MISMATCH"
    for i in range(len(EXPECTED)):
        assert classify(log(EXPECTED[:i]+EXPECTED[i+1:]))["status"]!="GUEST_CLOG_PASS"
        assert classify(log(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))["status"]!="GUEST_CLOG_PASS"
    for a,b in (("x"*1200,"x"*1199),(" tail=end",""),(" "*51+"second"," "*50+"second"),
                ("warning <general>: KODI_CLOG_NATIVE_MULTI","   info <general>: KODI_CLOG_NATIVE_MULTI"),
                ("component_suppressed=1","component_suppressed=0"),("broker_down=1","broker_down=0")):
        assert classify(log(EXPECTED).replace(a,b))["status"]!="GUEST_CLOG_PASS"
    assert classify(log(EXPECTED[:12]+["debug<general>:KODI_CLOG_NATIVE_HIDDEN_DEBUG"]+EXPECTED[12:]))["status"]!="GUEST_CLOG_PASS"
    assert classify(log(EXPECTED[:8]))["status"]!="GUEST_CLOG_PASS"
    assert classify(log(EXPECTED[:-1]+[FAIL]))["status"]!="GUEST_CLOG_PASS"
    print("KODI_WIIU_CLOG_CLASSIFIER_HOST_TEST_PASS (solo classificatore)")
def run(a):
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError("Pin esterno provider non corrispondente")
    rpx=verify_artifact(a.artifact.resolve())
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps(dict(cemu_sha256=a.cemu_sha,
        manifest_sha256=a.manifest_sha,rpx_sha256=RPX_SHA,source=SOURCE,previous_oracle_blob=PRIOR_BLOB,mode=a.mode),indent=2))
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
    if result["status"]=="GUEST_CLOG_PASS" and (not mode_ok or trap or reason=="LOG_LIMIT" or (not stopped and rc!=0)):
        result.update(status="GUEST_PASS_INVALID_PROVIDER_EVIDENCE",terminal="FAIL")
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["status"]=="GUEST_CLOG_PASS"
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
