#!/usr/bin/env python3
"""Gate VideoPicture: oracolo originale VideoBuffer intatto più metadata/ownership.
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
SOURCE="3afd3597df8a099bc0ee616401a25a8dbc818465"
RPX_SHA="b0e74ee996214266160cf4a7c36c00146726a2a21f2d174f8930954c2d7b6812"
ORIGINAL_GATE_BLOB="bb41dcd7e8f9dd9fe67d4e031e2bb29848843423"
SHARED_GATE_BLOB="a930bfaba42258eecad4415845c82254de7b710a"

def git_blob(p):
    data=p.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()

def load_oracle():
    path=CI/"kodi-buffer-cemu/gate.py"
    if git_blob(path)!=ORIGINAL_GATE_BLOB or git_blob(CI/"cemu/gate.py")!=SHARED_GATE_BLOB:
        raise ValueError("Classificatore originale non più identico al run stock")
    spec=importlib.util.spec_from_file_location("original_buffer_gate",path)
    gate=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    return gate

oracle=load_oracle()


RPX_BYTES=1387727
PREFIX="KODI_WIIU_PICTURE_"
PASS=PREFIX+"PASS rc=0 (bounded original methods, not full VideoPlayer)"
FAIL=PREFIX+"FAIL rc=1 (bounded original methods, not full VideoPlayer)"

def expected():
    values=[PREFIX+"META crop=1 sar=1 dar_cache=1 side_data=1 hints=1 duplicate=1 compare=1 flags=1 qtable=1"]
    for hw in (1,0):
        for i in range(8):
            values.append(PREFIX+f"FRAME hw={hw} index={i} id={int(i!=0)} pts={i*40000} width=96 height=48 display=96x48 crc={oracle.ORACLE[i]} dar=1 copy=1 params=1 moved=1 dts=1")
        values += [PREFIX+f"DECODE hw={hw} sent=8 before={3 if hw else 8} after=8 timebase=1000000",
                   PREFIX+f"HELD hw={hw} after_decoder_close=1 pts=0 copy=8 reuse=6",
                   PREFIX+f"POOL hw={hw} weak_alive=1 destructor_expired=1 worker=1"]
    return oracle.expected_markers()+values+[PASS]

def classify(log):
    old=oracle.classify(log)
    markers=[]
    terminal=[]
    exits=[]
    for i,line in enumerate(log.splitlines()):
        if "[OSConsole] " in line:
            value=line.split("[OSConsole] ",1)[1].strip()
            if value.startswith((PREFIX,oracle.PREFIX,oracle.DECODE)):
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
    elif old["status"]!="GUEST_CORE_PASS":
        result.update(status="LEGACY_ORACLE_FAILED",terminal="FAIL")
    else:
        result.update(status="GUEST_PICTURE_PASS",terminal="PASS",legacy_markers=24,
                      picture_markers=len(expected())-24,frames=16)
    return result

def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-picture-gate.rpx"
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
    assert len(oracle.expected_markers())==24
    assert len(values)==48
    assert classify(log(values))["status"]=="GUEST_PICTURE_PASS"
    assert classify(log(values,""))["status"]=="WAITING_FOR_GUEST_EXIT"
    assert classify(log(values,oracle.EXIT.replace("(0)","(1)")))["status"]=="GUEST_EXIT_MISMATCH"
    for i in range(len(values)):
        assert classify(log(values[:i]+values[i+1:]))["status"]!="GUEST_PICTURE_PASS"
        assert classify(log(values[:i]+[values[i]]+values[i:]))["status"]!="GUEST_PICTURE_PASS"
    for first,second in (("duplicate=1","duplicate=0"),("dar_cache=1","dar_cache=0"),
                         ("params=1","params=0"),("destructor_expired=1","destructor_expired=0"),
                         ("pts=280000","pts=280001"),("qtable=1","qtable=0"),
                         (oracle.ORACLE[0],"0/0/0")):
        assert classify(log(values).replace(first,second))["status"]!="GUEST_PICTURE_PASS"
    assert classify(log(values[:24]))["status"]!="GUEST_PICTURE_PASS"
    assert classify(log(values[:-1]+[FAIL]))["status"]!="GUEST_PICTURE_PASS"
    assert classify("\n".join(values)+"\n"+oracle.EXIT)["status"]!="GUEST_PICTURE_PASS"
    print("KODI_WIIU_PICTURE_CLASSIFIER_HOST_TEST_PASS (solo classificatore)")

def run(a):
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError("Pin esterno provider non corrispondente")
    rpx=verify_artifact(a.artifact.resolve())
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps(dict(cemu_sha256=a.cemu_sha,
        manifest_sha256=a.manifest_sha,rpx_sha256=RPX_SHA,source=SOURCE,
        oracle_blob=ORIGINAL_GATE_BLOB,mode=a.mode),indent=2))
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
    if result["status"]=="GUEST_PICTURE_PASS" and (not mode_ok or trap or reason=="LOG_LIMIT"
        or (not stopped and returncode!=0)):
        result.update(status="GUEST_PASS_INVALID_PROVIDER_EVIDENCE",terminal="FAIL")
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["status"]=="GUEST_PICTURE_PASS"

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
