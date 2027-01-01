#!/usr/bin/env python3
"""Execute unchanged strict VFS oracle with exact same-run candidate only."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
from verify_combined_package import verify
CI=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--provider-run",type=int,required=True)
    for arg in ("package","artifact","host","output"):p.add_argument("--"+arg,type=Path,required=True)
    p.add_argument("--cemu-sha",required=True);p.add_argument("--manifest-sha",required=True)
    p.add_argument("--mode",choices=("jit","interp"),required=True);p.add_argument("--seconds",type=int,required=True)
    a=p.parse_args()
    wanted=(a.cemu_sha,a.manifest_sha)
    if not all(re.fullmatch(r"[a-f0-9]{64}",v) for v in wanted) or str(a.provider_run)!=os.environ.get("GITHUB_RUN_ID"):
        raise ValueError("Provider della stessa build richiesto")
    def provider(package):
        actual=verify(package)
        if actual!=wanted:raise ValueError("Provider non corrispondente")
        return actual
    provider(a.package)
    strict_path=CI/"vfs-abi-cemu/gate.py"
    if hashlib.sha256(strict_path.read_bytes()).hexdigest()!="e3e79835710c308ca474d24694a4566cd61c22955874401fca08bf6f8c7981cb":
        raise ValueError("Oracle VFS modificato")
    sys.path.insert(0,str(CI/"cemu-verified-runtime"))
    import launcher
    launcher.verify_patched_package=provider
    launcher.CEMU_SHA,launcher.MANIFEST_SHA=wanted
    spec=importlib.util.spec_from_file_location("strict_vfs",strict_path)
    strict=importlib.util.module_from_spec(spec);spec.loader.exec_module(strict)
    strict.self_test()
    ok=strict.run(a)
    result=json.loads((a.output/"summary.json").read_text())
    # Old actual guest accepted far read-only cursor in both modes; do not regress.
    result["same_provider_run"]=a.provider_run
    result["previous_far_seek_preserved"]=result.get("far_seek",{}).get("accepted",False) if result.get("far_seek") else False
    result["ok"]=bool(ok and result["previous_far_seek_preserved"])
    if not result["ok"]:result["status"]="GUEST_WIIU_VFS_FAIL"
    (a.output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["ok"]
if __name__=="__main__":raise SystemExit(0 if main() else 1)
