#!/usr/bin/env python3
"""Gate reale FFmpegExtraData padding PPC, oracolo host/guest originale e provider Cemu sperimentale verificato."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-extradata-padding-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="70a12cbbb34dedd59ab4fc69d51ddcc720d33860bf33feca34161f6e81d1d21f":
    raise ValueError("Oracolo padding differenziale non corrispondente")
spec=importlib.util.spec_from_file_location("padding_oracle",ORACLE)
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
SOURCE="d04fb4542dd37a94654652d214a172b14129f4b8"
PINS={"original":(141367,"c91318888508c37ad894377e9b769730f9a97188bc62daeacd2a0994b6182be4","1b78894333243f1a334d1c1f73c2d1049655c3cebff0c617c518576e61c72fb0"),"corrected":(141423,"de362d92acfa6999ce43ba13443298369a6bee568747346829fbb59e7cf1f33a","defc1e3ed1231f3820ce07a54f26ef4f4228dd499aac6b8371f44f7bad3e93b4")}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_artifact(artifact,host,variant):
    RPX_BYTES,RPX_SHA,HOST_LOG_SHA=PINS[variant]
    p=artifact/f"kodi-wiiu-extradata-padding-{variant}.rpx"
    data=p.read_bytes()
    if len(data)!=RPX_BYTES or data[:6]!=b"\x7fELF\x01\x02" or data[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX pin mismatch")
    if (artifact/"source-commit.txt").read_text().splitlines()!=[SOURCE]:raise ValueError("Source pin mismatch")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:raise ValueError("RPX manifest mismatch")
    for v,(_,_,digest) in PINS.items():
        log=host/f"{v}.log"
        if sha(log)!=digest or not oracle.classify(log.read_text(),v)[0]:raise ValueError("Host differential mismatch")
    for folder in (artifact,host):
        if sha(folder/"padding-source-proof.txt")!="a270e756f48314b1ce5f662909efcf25abb4f7adb38fff7249aee31f5d33c291" or sha(folder/"original-source-proof.txt")!="90669900660f4fb658b6ee305faa4648a716b81594a546129dbbd751079f1809":raise ValueError("Source proof mismatch")
    if sha(artifact/"ffmpeg/ffmpeg-identity.txt")!="88121889a2b4af2a71b6a083f19c7c5066e37321ec5dac9c663b44641a6a43f5" or sha(artifact/"ffmpeg/installed.sha256")!="f9c3eefc8711675913406f9afdb4957970ccc9196ddd92c40b3418a470b459eb":raise ValueError("FFmpeg prefix mismatch")
    if sha(host/"original-baseline/ffmpeg-host-sha256.txt")!="77c318c477e710d2f84f7b18ab23c55bfc1d6d659e3626ad0487bfb4c5a87899":raise ValueError("Host FFmpeg prefix mismatch")
    for folder in (artifact,host):
        for v in PINS:
            text=(folder/f"{v}-symbols.txt").read_text()
            if any(x not in text for x in ("FFmpegExtraData::operator=("," T av_mallocz"," T av_free")):raise ValueError("Original symbols missing")
    return p

def classify_guest(log,variant):
    raw=[];exits=[];terminal=[]
    for i,line in enumerate(log.splitlines()):
        if "The title terminated the process by calling coreinit.exit(" in line:exits.append((i,line))
        if "[OSConsole] " not in line:continue
        value=line.split("[OSConsole] ",1)[1].strip()
        raw.append(value)
        if value==oracle.expected(variant)[-1]:terminal.append(i)
    ok,markers=oracle.classify("\n".join(raw),variant)
    ok=ok and len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith("coreinit.exit(0)")
    return {"ok":ok,"markers":markers,"guest_exit":[x[1] for x in exits]}

def self_test():
    for variant in PINS:
        expected=oracle.expected(variant)
        def log(lines):return "\n".join("[OSConsole] "+x for x in lines)+"\nThe title terminated the process by calling coreinit.exit(0)"
        assert classify_guest(log(expected),variant)["ok"]
        assert not classify_guest(log(oracle.expected("corrected" if variant=="original" else "original")),variant)["ok"]
        assert not classify_guest(log(expected).replace("exit(0)","exit(1)"),variant)["ok"]
        assert not classify_guest(log(expected).split("The title terminated")[0],variant)["ok"]
        for i in range(len(expected)):
            assert not classify_guest(log(expected[:i]+expected[i+1:]),variant)["ok"]
            assert not classify_guest(log(expected[:i]+[expected[i]]+expected[i:]),variant)["ok"]
    print("KODI_WIIU_EXTRADATA_PADDING_CLASSIFIER_SELF_TEST_PASS")
def run(a):
    _,RPX_SHA,HOST_LOG_SHA=PINS[a.variant]
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError("Pin esterno provider non corrispondente")
    rpx=verify_artifact(a.artifact.resolve(),a.host.resolve(),a.variant)
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps(dict(cemu_sha256=a.cemu_sha,
        manifest_sha256=a.manifest_sha,rpx_sha256=RPX_SHA,source=SOURCE,mode=a.mode,variant=a.variant,
        actual_host_log_sha256=HOST_LOG_SHA,oracle_sha256=sha(ORACLE)),indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,lambda log: classify_guest(log,a.variant)["ok"])
    log=outcome["log"]
    result=classify_guest(log,a.variant)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:"[OSConsole] KODI_" in line)
    trap=[l for l in log.splitlines() if "CEMU_PPC_TRAP_TAKEN HLE" in l]
    reason=outcome["harness_reason"];stopped=outcome["host_stopped_by_harness"];rc=outcome["host_process_rc"]
    result.update(mode=a.mode,variant=a.variant,mode_verified=mode_ok,trap_diagnostics=trap,
        harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,
        rpx_sha256=RPX_SHA,cemu_sha256=outcome["cemu_sha256"],
        manifest_sha256=outcome["manifest_sha256"],source=SOURCE,
        actual_host_log_sha256=HOST_LOG_SHA)
    # coreinit.exit(0) termina il guest, non necessariamente la GUI Cemu.
    # Il launcher puo chiudere il provider soltanto dopo l\x27oracolo guest completo.
    result["guest_exit_verified"]=result["ok"]
    result["host_natural_exit"]=reason=="EMULATOR_EXITED" and not stopped
    result["host_cleanup_after_guest_exit"]=reason=="GUEST_TERMINAL" and result["guest_exit_verified"] and stopped
    lifecycle_ok=(reason=="GUEST_TERMINAL" or result["host_natural_exit"]) and rc==0
    result["ok"]=result["guest_exit_verified"] and mode_ok and not trap and lifecycle_ok
    result["status"]="GUEST_EXTRADATA_PADDING_PASS" if result["ok"] else "GUEST_EXTRADATA_PADDING_FAIL"
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["ok"]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--package",type=Path);p.add_argument("--artifact",type=Path);p.add_argument("--host",type=Path)
    p.add_argument("--cemu-sha");p.add_argument("--manifest-sha")
    p.add_argument("--variant",choices=list(PINS));p.add_argument("--mode",choices=["jit","interp"]);p.add_argument("--output",type=Path)
    p.add_argument("--seconds",type=int,choices=range(30,601))
    a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.host,a.cemu_sha,a.manifest_sha,a.mode,a.output,a.seconds,a.variant)):
        p.error("specificare tutti i pin e directory")
    raise SystemExit(0 if run(a) else 1)
if __name__=="__main__":
    main()
