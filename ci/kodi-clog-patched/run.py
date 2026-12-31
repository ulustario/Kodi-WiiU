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

SOURCE="f78a06a1660eaa1e3d53362f027fff8afce9615f"
RPX_SHA="88518a359cf2f3a1266dbcb80e16847d79ec98d201693f2ab6a06aaf92223fea"
RPX_BYTES=607070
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
    "info<general>:KODI_CLOG_NATIVE_UTF8 head="+"é€🎮"*151+" tail=end",
    "warning<general>:KODI_CLOG_NATIVE_NORMAL visible=1",
    "error<general>:KODI_CLOG_NATIVE_WORKER id=7",
    "info<wiiu-clog-extra>:KODI_CLOG_NATIVE_NAMED value=11",
    PREFIX+"ORACLE payloads=7 multiline_spaces=51 long_payload=1200 utf8_payload_bytes=1359 observer_full=1 string_replace=1 levels=1 invalid_level=1 component_suppressed=1 worker_joined=1",
    "info<general>:KODI_CLOG_NATIVE_RECREATE ok=1",
    PREFIX+"LIFETIME named_expired=1 general_expired=1 recreate=1 final_expired=1 broker_down=1",
    PASS,
]
EXPECTED=previous.EXPECTED+NEW

CHUNK_RE=re.compile(r"^\[WIIU_LOG_CHUNK ([1-9]\d*)/([1-9]\d*)\] (.*)$")
CHUNK_NAMES=["LONG","UTF8"]
def classify(log):
    legacy=previous.classify(log)
    markers=[]; terminal=[]; exits=[]
    chunks=[]; errors=[]; active=None
    def observe(i,value):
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
    for i,line in enumerate(log.splitlines()):
        if "[OSConsole] " in line:
            value=line.split("[OSConsole] ",1)[1]
            if value.startswith("[WIIU_LOG_CHUNK"):
                m=CHUNK_RE.fullmatch(value)
                if not m:
                    errors.append("invalid chunk syntax");active=None;continue
                idx,total=int(m[1]),int(m[2]);payload=m[3]
                size=len(payload.encode("utf-8"))
                if not 0<size<=192 or "\ufffd" in payload or total<2 or idx>total:
                    errors.append("invalid chunk size/utf8/index");active=None;continue
                if idx==1:
                    if active is not None:errors.append("interrupted chunk sequence")
                    active=dict(total=total,parts=[],sizes=[])
                if active is None or total!=active["total"] or idx!=len(active["parts"])+1:
                    errors.append("missing/duplicate/out-of-order chunk");active=None;continue
                active["parts"].append(payload);active["sizes"].append(size)
                if idx==total:
                    reconstructed="".join(active["parts"])
                    # I byte osservati, non una stringa attesa ricreata dal test.
                    typ=next((k for k in CHUNK_NAMES if "KODI_CLOG_NATIVE_"+k+" head=" in reconstructed),"unexpected")
                    chunks.append(dict(kind=typ,parts=total,sizes=active["sizes"],
                                       reconstructed_bytes=len(reconstructed.encode("utf-8"))))
                    observe(i,reconstructed)
                    active=None
                continue
            if active is not None:
                errors.append("chunk sequence interrupted by guest line");active=None
            observe(i,value)
        elif line==CONTINUATION:
            markers.append(line)
        elif "The title terminated the process by calling coreinit.exit(" in line:
            exits.append((i,line.strip()))
    if active is not None:errors.append("incomplete chunk sequence at end")
    result=dict(markers=markers,terminal=None,status="NO_GUEST_TERMINAL",legacy=legacy,
                guest_exit=[l for _,l in exits],chunk_sequences=chunks,chunk_errors=errors)
    if not terminal:
        if exits or legacy["terminal"]=="FAIL":
            result.update(status="GUEST_PREMATURE_EXIT_OR_LEGACY_FAIL",terminal="FAIL")
    elif len(terminal)!=1 or terminal[0][1]!=PASS:
        result.update(status="GUEST_FAIL_OR_AMBIGUOUS",terminal="FAIL")
    elif errors or [s["kind"] for s in chunks]!=CHUNK_NAMES or markers!=EXPECTED:
        result.update(status="GUEST_ORACLE_MISMATCH",terminal="FAIL")
    elif not exits:
        result["status"]="WAITING_FOR_GUEST_EXIT"
    elif len(exits)!=1 or exits[0][0]<terminal[0][0] or not exits[0][1].endswith(EXIT):
        result.update(status="GUEST_EXIT_MISMATCH",terminal="FAIL")
    elif legacy["status"]!="GUEST_PLATFORM_LOG_PASS":
        result.update(status="LEGACY_ORACLE_FAILED",terminal="FAIL")
    else:
        result.update(status="GUEST_CLOG_PASS",terminal="PASS",platform_lines=8,clog_lines=13)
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
    assert len(EXPECTED)==21
    def raw(value):
        if "<" in value and ">:KODI_CLOG_NATIVE_" in value:
            level,tail=value.split("<",1)
            name,payload=tail.split(">:",1)
            return "2026-01-01 12:00:00.001 T:12345 "+level.rjust(7)+" <"+name+">: "+payload
        return value
    def chunks(text):
        b=text.encode("utf-8");parts=[];begin=0
        while begin<len(b):
            end=min(begin+192,len(b))
            while end<len(b) and end>begin and b[end]&0xc0==0x80:end-=1
            if end==begin:end=min(begin+192,len(b))
            parts.append(b[begin:end].decode("utf-8"));begin=end
        return [f"[WIIU_LOG_CHUNK {i+1}/{len(parts)}] "+p for i,p in enumerate(parts)]
    def raw_rows(values):
        rows=[]
        for value in values:
            line=raw(value)
            if any("KODI_CLOG_NATIVE_"+k+" head=" in line for k in CHUNK_NAMES):
                rows+=chunks(line)
            else:
                rows.append(line)
        return rows
    def log_rows(rows,exit_line=EXIT):
        return "\n".join("[12:00:00] [OSConsole] "+v for v in rows)+"\n"+exit_line
    def log(values,exit_line=EXIT):
        return log_rows(raw_rows(values),exit_line)
    assert classify(log(EXPECTED))["status"]=="GUEST_CLOG_PASS"
    assert classify(log(EXPECTED,""))["status"]=="WAITING_FOR_GUEST_EXIT"
    assert classify(log(EXPECTED,EXIT.replace("(0)","(1)")))["status"]=="GUEST_EXIT_MISMATCH"
    for i in range(len(EXPECTED)):
        assert classify(log(EXPECTED[:i]+EXPECTED[i+1:]))["status"]!="GUEST_CLOG_PASS"
        assert classify(log(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))["status"]!="GUEST_CLOG_PASS"
    rows=raw_rows(EXPECTED)
    for i,line in enumerate(rows):
        if line.startswith("[WIIU_LOG_CHUNK"):
            assert classify(log_rows(rows[:i]+rows[i+1:]))["status"]!="GUEST_CLOG_PASS"
            assert classify(log_rows(rows[:i]+[line]+rows[i:]))["status"]!="GUEST_CLOG_PASS"
            assert classify(log_rows(rows[:i]+[line[:-1]]+rows[i+1:]))["status"]!="GUEST_CLOG_PASS"
            if i+1<len(rows) and rows[i+1].startswith("[WIIU_LOG_CHUNK"):
                assert classify(log_rows(rows[:i]+[rows[i+1],line]+rows[i+2:]))["status"]!="GUEST_CLOG_PASS"
    for a,b in (("x"*100,"x"*99),(" tail=end",""),("é€🎮","é€"),
                (" "*51+"second"," "*50+"second"),
                ("warning <general>: KODI_CLOG_NATIVE_MULTI","   info <general>: KODI_CLOG_NATIVE_MULTI"),
                ("component_suppressed=1","component_suppressed=0"),("broker_down=1","broker_down=0")):
        assert classify(log(EXPECTED).replace(a,b))["status"]!="GUEST_CLOG_PASS"
    assert classify(log_rows([raw(v) for v in EXPECTED]))["status"]!="GUEST_CLOG_PASS"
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
