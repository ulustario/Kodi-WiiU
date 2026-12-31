#!/usr/bin/env python3
"""Gate AddData/Reset Kodi originali, decoder reale."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher

SOURCE="6198d28a952f2e6fa3c018e31de4f7258c2bf11f"
RPX_SHA="12eebcc5bdf213b61c30bbbda802bad56ab3b77bd53fe980f6e573b3339ac8d9"
RPX_BYTES=2079021
PREFIX="KODI_WIIU_ADDDATA_"
PASS=PREFIX+"PASS rc=0 (original AddData/Reset, not full GetPicture)"
FAIL=PREFIX+"FAIL rc=1 (original AddData/Reset, not full GetPicture)"
EXIT="The title terminated the process by calling coreinit.exit(0)"
CRC=(
    "2f363f3a/3d5fa1e3/22439648","102573f0/d316c2e2/b144c407",
    "fb49a407/62e49376/362b0468","4928363f/8fd948ca/a74cff5f",
    "bfa067d9/174a3cb5/066219e4","84612307/76e5c85b/68aec7e2",
    "8b721252/e7d1e699/dc83a9bf","db0b7f3d/2ab1dd0e/790bfd51",
)
DROP_PREFIX="CDVDVideoCodecFFmpeg::CDropControl: "
DROP_RE=re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3} T:\s*\d+\s+([A-Za-z]+) <general>: (CDVDVideoCodecFFmpeg::CDropControl: .*)$")
RETRY_RE=re.compile(r"^KODI_ADDDATA_TRACE retries hw=([01]) gen=([01]) count=(\d+)$")
ERRORS=("av_packet_alloc failed","KODI_ADDDATA_TRACE bridge_failed")
def expected():
    values=["info<general>:"+DROP_PREFIX+"calculated diff time: 40000",
            "info<general>:"+DROP_PREFIX+"lost diff",
            "info<general>:"+DROP_PREFIX+"calculated diff time: 40000",
            PREFIX+"DROPCTRL valid=1 diff=40000 drop_keeps=1 lost=1 reset_true=1 reset_false=1"]
    for hw in (1,0):
        values.append(PREFIX+f"BEGIN hw={hw} null_context=1 null_packet=1")
        for gen in (0,1):
            if gen:
                values.append(PREFIX+f"RESET hw={hw} actual_flush=1 frame_unref=1 graph_freed=1 supplied_counters_reset=1 dropctrl_reset=1 held=1")
            for i in range(8):
                values.append(PREFIX+f"FRAME hw={hw} gen={gen} index={i} pts={i*40000} crc={CRC[i]} moved=1 dts=1 held=1")
            values.append(PREFIX+f"DECODE hw={hw} gen={gen} accepted=8 frames=8 before={3 if hw else 8} eagain={0 if hw else 1} convergence=1")
        values += [PREFIX+f"EXPLICIT_RESET hw={hw} started=0 input=0 pts_invalid=1 convergence=1 held=1",
                   PREFIX+f"SEEK hw={hw} packet_preserved=1 avio_seek=1 held_after_close=1",
                   PREFIX+f"POOL hw={hw} weak_alive=1 final_expired=1"]
    return values+[PASS]
EXPECTED=expected()

def classify(log):
    markers=[]; terminal=[]; exits=[]; retries=[]; errors=[]
    for i,line in enumerate(log.splitlines()):
        if "[OSConsole] " in line:
            value=line.split("[OSConsole] ",1)[1].strip()
            if any(e in value for e in ERRORS):
                errors.append(value)
            if value.startswith(PREFIX):
                markers.append(value)
                if value in (PASS,FAIL):
                    terminal.append((i,value))
            elif DROP_PREFIX in value:
                m=DROP_RE.fullmatch(value)
                if m:
                    level,payload=m.groups()
                    markers.append(level.lower()+"<general>:"+payload)
                else:
                    markers.append("INVALID_DROP_LOG:"+value)
            elif value.startswith("KODI_ADDDATA_TRACE retries"):
                m=RETRY_RE.fullmatch(value)
                if m:retries.append(tuple(map(int,m.groups())))
                else:errors.append(value)
        elif "The title terminated the process by calling coreinit.exit(" in line:
            exits.append((i,line.strip()))
    retry_ok=len(retries)==4 and [(h,g) for h,g,_ in retries]==[(1,0),(1,1),(0,0),(0,1)] and all((n==0 if h else n>0) for h,g,n in retries)
    result=dict(markers=markers,terminal=None,status="NO_GUEST_TERMINAL",guest_exit=[l for _,l in exits],
                retry_counts=retries,errors=errors)
    if not terminal:
        if exits:
            result.update(status="GUEST_PREMATURE_EXIT",terminal="FAIL")
    elif len(terminal)!=1 or terminal[0][1]!=PASS:
        result.update(status="GUEST_FAIL_OR_AMBIGUOUS",terminal="FAIL")
    elif markers!=EXPECTED or errors or not retry_ok:
        result.update(status="GUEST_ORACLE_MISMATCH",terminal="FAIL")
    elif not exits:
        result["status"]="WAITING_FOR_GUEST_EXIT"
    elif len(exits)!=1 or exits[0][0]<terminal[0][0] or not exits[0][1].endswith(EXIT):
        result.update(status="GUEST_EXIT_MISMATCH",terminal="FAIL")
    else:
        result.update(status="GUEST_ADDDATA_PASS",terminal="PASS",frames=32,reset_paths=4)
    return result
def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-adddata-gate.rpx"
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
    assert len(EXPECTED)==51
    def raw(value):
        if value.startswith("info<general>:"+DROP_PREFIX):
            return "2026-01-01 12:00:00.001 T:12345    info <general>: "+value.split(">:",1)[1]
        return value
    def log(values,exit_line=EXIT):
        rows=[]
        for value in values:
            if value.startswith(PREFIX+"DECODE "):
                hw=int(re.search(r"hw=([01])",value)[1]);gen=int(re.search(r"gen=([01])",value)[1])
                rows.append(f"KODI_ADDDATA_TRACE retries hw={hw} gen={gen} count={0 if hw else 2}")
            rows.append(raw(value))
        return "\n".join("[12:00:00] [OSConsole] "+l for l in rows)+"\n"+exit_line
    assert classify(log(EXPECTED))["status"]=="GUEST_ADDDATA_PASS"
    assert classify(log(EXPECTED,""))["status"]=="WAITING_FOR_GUEST_EXIT"
    assert classify(log(EXPECTED,EXIT.replace("(0)","(1)")))["status"]=="GUEST_EXIT_MISMATCH"
    for i in range(len(EXPECTED)):
        assert classify(log(EXPECTED[:i]+EXPECTED[i+1:]))["status"]!="GUEST_ADDDATA_PASS"
        assert classify(log(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))["status"]!="GUEST_ADDDATA_PASS"
    for a,b in (("eagain=1","eagain=0"),("graph_freed=1","graph_freed=0"),
                ("count=2","count=0"),("actual_flush=1","actual_flush=0"),
                (CRC[0],"0/0/0"),("calculated diff time: 40000","calculated diff time: 40001")):
        assert classify(log(EXPECTED).replace(a,b))["status"]!="GUEST_ADDDATA_PASS"
    assert classify(log(EXPECTED).replace(EXIT,"[12:00:00] [OSConsole] av_packet_alloc failed\n"+EXIT))["status"]!="GUEST_ADDDATA_PASS"
    assert classify(log(EXPECTED[:-1]+[FAIL]))["status"]!="GUEST_ADDDATA_PASS"
    print("KODI_WIIU_ADDDATA_CLASSIFIER_HOST_TEST_PASS (solo classificatore)")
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
    if result["status"]=="GUEST_ADDDATA_PASS" and (not mode_ok or trap or reason=="LOG_LIMIT" or (not stopped and rc!=0)):
        result.update(status="GUEST_PASS_INVALID_PROVIDER_EVIDENCE",terminal="FAIL")
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["status"]=="GUEST_ADDDATA_PASS"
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
