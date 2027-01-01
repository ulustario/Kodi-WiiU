#!/usr/bin/env python3
"""Gate differenziale PPC originale/corretto con due binari immutabili e oracolo host."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-utf8-f0-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="2914c72bd9274a0cd9b1155f4f49c85b419599f1bc3b302cc8a0a293b049d4d3":
    raise ValueError("Oracolo F0 non corrispondente")
spec=importlib.util.spec_from_file_location("f0_oracle",ORACLE);oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
SOURCE="90ba42521193191e6bcaf44037ad1639f58e6813"
SOURCE_PROOF="a7e4dd4646a3b6301dfc39fc0f1c6d5b45f073c31e84f63660a0a84ca879adfd"
RPX={
    "original": {
        "sha": "6224af3c2cc478738ece65fb4ae840a7c9bc1f769db259c33250c0272dc68585",
        "bytes": 80190
    },
    "corrected": {
        "sha": "a02e09cdf7303ee80ecdec420576be15573497ecd5f4304586323bfba975dbbb",
        "bytes": 80189
    }
}
HOST_LOG={
    "original": "c048e8b9c7f7ce38d5f04c8f18c0080e100431ca6fc1ad11a6682fc3ba023329",
    "corrected": "16aac6ff5ee4cf5c404958dd4f9d5cee15861a2986474c7c8c91eb289b8554d6"
}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def verify_artifact(artifact,host):
    if (artifact/"source-commit.txt").read_text().splitlines()!=[SOURCE]:raise ValueError("Commit non corrispondente")
    for d in (artifact,host):
        if sha(d/"utf8-f0-source-proof.txt")!=SOURCE_PROOF:raise ValueError("Prova sorgenti non corrispondente")
    result={}
    for variant,expected in RPX.items():
        p=artifact/("kodi-wiiu-utf8-f0-"+variant+".rpx");data=p.read_bytes()
        if len(data)!=expected["bytes"] or data[:6]!=b"\x7fELF\x01\x02" or data[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=expected["sha"]:raise ValueError("RPX non corrispondente "+variant)
        if (artifact/"SHA256SUMS").read_text().splitlines().count(expected["sha"]+"  "+p.name)!=1:raise ValueError("Manifest RPX incoerente")
        if "CUtf8Utils::checkStrForUtf8(" not in (artifact/(variant+"-linked-symbols.txt")).read_text():raise ValueError("Simbolo autentico assente")
        h=host/(variant+".log")
        if sha(h)!=HOST_LOG[variant] or not oracle.classify(h.read_text(),variant=="original"):raise ValueError("Prova host non corrispondente "+variant)
        result[variant]=p
    return result
def classify_guest(log,variant):
    raw=[];exits=[];terminal=[]
    for i,line in enumerate(log.splitlines()):
        if "The title terminated the process by calling coreinit.exit(" in line:exits.append((i,line))
        if "[OSConsole] " not in line:continue
        value=line.split("[OSConsole] ",1)[1].strip()
        raw.append(value)
        if value==oracle.expected(variant=="original")[-1]:terminal.append(i)
    ok=oracle.classify("\n".join(raw),variant=="original") and len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith("coreinit.exit(0)")
    return {"ok":ok,"markers":[x for x in raw if x.startswith("KODI_WIIU_UTF8_F0_")],"guest_exit":[x[1] for x in exits]}
def self_test():
    for variant in RPX:
        e=oracle.expected(variant=="original")
        def log(lines):return "\n".join("[OSConsole] "+x for x in lines)+"\nThe title terminated the process by calling coreinit.exit(0)"
        assert classify_guest(log(e),variant)["ok"]
        assert not classify_guest(log(e).replace("exit(0)","exit(1)"),variant)["ok"]
        assert not classify_guest(log(e).split("The title terminated")[0],variant)["ok"]
        assert not classify_guest(log(e),"corrected" if variant=="original" else "original")["ok"]
        for i in range(len(e)):
            assert not classify_guest(log(e[:i]+e[i+1:]),variant)["ok"]
            assert not classify_guest(log(e[:i]+[e[i]]+e[i:]),variant)["ok"]
    print("KODI_WIIU_UTF8_F0_PATCHED_CLASSIFIER_SELF_TEST_PASS")
def run(a):
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:raise ValueError("Pin provider non corrispondente")
    paths=verify_artifact(a.artifact.resolve(),a.host.resolve())
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    results={}
    for variant,rpx in paths.items():
        path=output/variant;path.mkdir(parents=True,exist_ok=True)
        (path/"input-proof.json").write_text(json.dumps(dict(cemu_sha256=a.cemu_sha,manifest_sha256=a.manifest_sha,rpx_sha256=RPX[variant]["sha"],source=SOURCE,mode=a.mode,variant=variant,actual_host_log_sha256=HOST_LOG[variant]),indent=2))
        outcome=launcher.run_guest(a.package,rpx,path,a.mode,a.seconds,lambda log:classify_guest(log,variant)["ok"])
        log=outcome["log"];result=classify_guest(log,variant)
        mode_ok=launcher.mode_verified(log,a.mode,lambda line:"[OSConsole] KODI_" in line)
        trap=[l for l in log.splitlines() if "CEMU_PPC_TRAP_TAKEN HLE" in l]
        reason=outcome["harness_reason"];stopped=outcome["host_stopped_by_harness"];rc=outcome["host_process_rc"]
        result.update(mode=a.mode,variant=variant,mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,rpx_sha256=RPX[variant]["sha"],cemu_sha256=outcome["cemu_sha256"],manifest_sha256=outcome["manifest_sha256"],source=SOURCE)
        result["guest_exit_verified"]=result["ok"]
        result["host_natural_exit"]=reason=="EMULATOR_EXITED" and not stopped
        result["host_cleanup_after_guest_exit"]=reason=="GUEST_TERMINAL" and result["guest_exit_verified"] and stopped
        result["ok"]=result["guest_exit_verified"] and mode_ok and not trap and (reason=="GUEST_TERMINAL" or result["host_natural_exit"]) and rc==0
        results[variant]=result
        (path/"summary.json").write_text(json.dumps(result,indent=2))
    ok=all(x["ok"] for x in results.values()) and len(results)==2
    summary={"ok":ok,"mode":a.mode,"status":"GUEST_UTF8_F0_DIFFERENTIAL_PASS" if ok else "GUEST_UTF8_F0_DIFFERENTIAL_FAIL","variants":results}
    (output/"summary.json").write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
    return ok
def main():
    p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true")
    p.add_argument("--package",type=Path);p.add_argument("--artifact",type=Path);p.add_argument("--host",type=Path)
    p.add_argument("--cemu-sha");p.add_argument("--manifest-sha");p.add_argument("--mode",choices=["jit","interp"]);p.add_argument("--output",type=Path)
    p.add_argument("--seconds",type=int,choices=range(30,601));a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.host,a.cemu_sha,a.manifest_sha,a.mode,a.output,a.seconds)):p.error("specificare tutti i pin e directory")
    raise SystemExit(0 if run(a) else 1)
if __name__=="__main__":main()
