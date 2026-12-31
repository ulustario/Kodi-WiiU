#!/usr/bin/env python3
"""Gate controlli codec: oracolo VideoPicture/VideoBuffer intatto più statistiche.
Nessuna modifica del codice Kodi, del gate originale o della trap nativa."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
SOURCE="dbd4e2da29cbed222d002197f4424943fd528669"
RPX_SHA="2f4dfe88212a0b27e6358eb9890f0995ef0480e2272046cbc7a8400edaa24ba8"
ORIGINAL_GATE_BLOB="bb41dcd7e8f9dd9fe67d4e031e2bb29848843423"
SHARED_GATE_BLOB="a930bfaba42258eecad4415845c82254de7b710a"

def git_blob(p):
    data=p.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()

PICTURE_GATE_BLOB="5961786571cb289beccaf64708ad741a6477661c"
def load_picture():
    path=CI/"kodi-picture-patched/run.py"
    if git_blob(path)!=PICTURE_GATE_BLOB:
        raise ValueError("Classificatore VideoPicture originale non corrispondente")
    spec=importlib.util.spec_from_file_location("original_picture_gate",path)
    gate=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    return gate
picture=load_picture()
oracle=picture.oracle
RPX_BYTES=1393911
PREFIX="KODI_WIIU_CODEC_STATE_"
PASS=PREFIX+"PASS rc=0 (bounded original controls, not AddData/GetPicture)"
FAIL=PREFIX+"FAIL rc=1 (bounded original controls, not AddData/GetPicture)"

def expected():
    values=[PREFIX+"NEGATIVE null_context=1 null_frame=1 nop_pts=1 dts_fallback=1 supplied_counters=1 counter_reset=1 converge_accessor=1 no_secondary_hw=1"]
    for hw in (1,0):
        for i in range(8):
            values.append(PREFIX+f"FRAME hw={hw} index={i} pts={i*40000} crc={oracle.ORACLE[i]} discard=1 restore=1 skip_count=1 reset=1 drop_flag=1 moved=1")
        values += [PREFIX+f"DECODE hw={hw} sent=8 before={3 if hw else 8} after=8 timebase=1000000",
                   PREFIX+f"AFTER hw={hw} frames=8 control_restored=1 no_secondary_hw=1"]
    return picture.expected()+values+[PASS]

def classify(log):
    old=picture.classify(log)
    markers=[]
    terminal=[]
    exits=[]
    for i,line in enumerate(log.splitlines()):
        if "[OSConsole] " in line:
            value=line.split("[OSConsole] ",1)[1].strip()
            if value.startswith((PREFIX,picture.PREFIX,oracle.PREFIX,oracle.DECODE)):
                markers.append(value)
                if value in (PASS,FAIL):
                    terminal.append((i,value))
        elif "The title terminated the process by calling coreinit.exit(" in line:
            exits.append((i,line.strip()))
    result=dict(markers=markers,terminal=None,status="NO_GUEST_TERMINAL",legacy=old,
                guest_exit=[l for _,l in exits])
    if not terminal:
        if exits or old["terminal"]=="FAIL":
            result.update(status="GUEST_PREMATURE_EXIT_OR_LEGACY_FAIL",terminal="FAIL")
        return result
    if len(terminal)!=1 or terminal[0][1]!=PASS:
        result.update(status="GUEST_FAIL_OR_AMBIGUOUS",terminal="FAIL")
    elif markers!=expected():
        result.update(status="GUEST_ORACLE_MISMATCH",terminal="FAIL")
    elif not exits:
        result["status"]="WAITING_FOR_GUEST_EXIT"
    elif len(exits)!=1 or exits[0][0]<terminal[0][0] or not exits[0][1].endswith(oracle.EXIT):
        result.update(status="GUEST_EXIT_MISMATCH",terminal="FAIL")
    elif old["status"]!="GUEST_PICTURE_PASS":
        result.update(status="LEGACY_ORACLE_FAILED",terminal="FAIL")
    else:
        result.update(status="GUEST_CODEC_STATE_PASS",terminal="PASS",legacy_markers=48,
                      codec_state_markers=len(expected())-48,frames=16)
    return result
def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-codec-state-gate.rpx"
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
    values=expected()
    def log(lines,exit_line=oracle.EXIT):
        return "\n".join("[12:00:00] [OSConsole] "+l for l in lines)+"\n"+exit_line
    assert len(picture.expected())==48
    assert len(values)==70
    assert classify(log(values))["status"]=="GUEST_CODEC_STATE_PASS"
    assert classify(log(values,""))["status"]=="WAITING_FOR_GUEST_EXIT"
    assert classify(log(values,oracle.EXIT.replace("(0)","(1)")))["status"]=="GUEST_EXIT_MISMATCH"
    for i in range(len(values)):
        assert classify(log(values[:i]+values[i+1:]))["status"]!="GUEST_CODEC_STATE_PASS"
        assert classify(log(values[:i]+[values[i]]+values[i:]))["status"]!="GUEST_CODEC_STATE_PASS"
    for first,second in (("duplicate=1","duplicate=0"),("dar_cache=1","dar_cache=0"),
                         ("discard=1","discard=0"),("skip_count=1","skip_count=0"),
                         ("counter_reset=1","counter_reset=0"),("drop_flag=1","drop_flag=0"),
                         ("pts=280000","pts=280001"),("qtable=1","qtable=0"),
                         (oracle.ORACLE[0],"0/0/0")):
        assert classify(log(values).replace(first,second))["status"]!="GUEST_CODEC_STATE_PASS"
    assert classify(log(values[:48]))["status"]!="GUEST_CODEC_STATE_PASS"
    assert classify(log(values[:-1]+[FAIL]))["status"]!="GUEST_CODEC_STATE_PASS"
    assert classify("\n".join(values)+"\n"+oracle.EXIT)["status"]!="GUEST_CODEC_STATE_PASS"
    print("KODI_WIIU_CODEC_STATE_CLASSIFIER_HOST_TEST_PASS (solo classificatore)")

def run(a):
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError("Pin esterno provider non corrispondente")
    rpx=verify_artifact(a.artifact.resolve())
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps(dict(cemu_sha256=a.cemu_sha,
        manifest_sha256=a.manifest_sha,rpx_sha256=RPX_SHA,source=SOURCE,
        oracle_blob=ORIGINAL_GATE_BLOB,picture_oracle_blob=PICTURE_GATE_BLOB,mode=a.mode),indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,
        lambda log: bool(classify(log)["terminal"]))
    log=outcome["log"]
    result=classify(log)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line: "[OSConsole] KODI_" in line)
    trap=[l for l in log.splitlines() if "CEMU_PPC_TRAP_TAKEN HLE" in l]
    reason=outcome["harness_reason"]
    stopped=outcome["host_stopped_by_harness"]
    returncode=outcome["host_process_rc"]
    result.update(mode=a.mode,mode_verified=mode_ok,trap_diagnostics=trap,
        harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=returncode,
        rpx_sha256=RPX_SHA,cemu_sha256=outcome["cemu_sha256"],
        manifest_sha256=outcome["manifest_sha256"],source=SOURCE)
    if result["status"]=="GUEST_CODEC_STATE_PASS" and (not mode_ok or trap or reason=="LOG_LIMIT"
        or (not stopped and returncode!=0)):
        result.update(status="GUEST_PASS_INVALID_PROVIDER_EVIDENCE",terminal="FAIL")
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["status"]=="GUEST_CODEC_STATE_PASS"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--package",type=Path)
    p.add_argument("--artifact",type=Path)
    p.add_argument("--cemu-sha")
    p.add_argument("--manifest-sha")
    p.add_argument("--mode",choices=["jit","interp"])
    p.add_argument("--output",type=Path)
    p.add_argument("--seconds",type=int,choices=range(30,601))
    a=p.parse_args()
    if a.self_test:
        self_test()
        return
    if not all((a.package,a.artifact,a.cemu_sha,a.manifest_sha,a.mode,a.output,a.seconds)):
        p.error("specificare tutti i pin e directory")
    raise SystemExit(0 if run(a) else 1)

if __name__=="__main__":
    main()
