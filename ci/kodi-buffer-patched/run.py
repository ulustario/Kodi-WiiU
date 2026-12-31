#!/usr/bin/env python3
"""Confronto VideoBuffer immutato con provider Cemu sperimentale già verificato.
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
SOURCE="f289ad167b6b28d9ef7cfdf1427793fd1df05252"
RPX_SHA="6ab10fceb59afb2268bad823713b5df6ca2b0a42f8485c4a35386ab5cf4c5d61"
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

def classify(log,mode,reason,stopped,returncode):
    result=oracle.classify(log)
    mode_ok=launcher.mode_verified(log,mode,lambda line: "[OSConsole] KODI_" in line)
    trap=[l for l in log.splitlines() if "CEMU_PPC_TRAP_TAKEN HLE" in l]
    result.update(mode=mode,mode_verified=mode_ok,trap_diagnostics=trap,
                  harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=returncode)
    if result["status"]=="GUEST_CORE_PASS" and (not mode_ok or trap or reason=="LOG_LIMIT"
         or (not stopped and returncode!=0)):
        result["status"]="GUEST_PASS_INVALID_PROVIDER_EVIDENCE"
        result["terminal"]="FAIL"
    return result

def run(a):
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError("Pin esterno provider non corrispondente")
    rpx=oracle.verify_artifact(a.artifact.resolve(),SOURCE,RPX_SHA)
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps(
       dict(cemu_sha256=a.cemu_sha,manifest_sha256=a.manifest_sha,rpx_sha256=RPX_SHA,source=SOURCE,
            oracle_blob=ORIGINAL_GATE_BLOB,mode=a.mode),indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,
        lambda log: bool(oracle.classify(log)["terminal"]))
    result=classify(outcome["log"],a.mode,outcome["harness_reason"],
                    outcome["host_stopped_by_harness"],outcome["host_process_rc"])
    result.update(rpx_sha256=RPX_SHA,cemu_sha256=outcome["cemu_sha256"],
                  manifest_sha256=outcome["manifest_sha256"],source=SOURCE)
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["status"]=="GUEST_CORE_PASS"


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--package",type=Path,required=True)
    p.add_argument("--artifact",type=Path,required=True)
    p.add_argument("--cemu-sha",required=True)
    p.add_argument("--manifest-sha",required=True)
    p.add_argument("--mode",choices=["jit","interp"],required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--seconds",type=int,required=True,choices=range(30,601))
    raise SystemExit(0 if run(p.parse_args()) else 1)

if __name__=="__main__":
    main()
