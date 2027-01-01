#!/usr/bin/env python3
"""Execute unchanged strict CPython+TSS oracle on same-run provider only."""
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
    strict_path=CI/"kodi-python-core-tss-cemu/gate.py"
    if hashlib.sha256(strict_path.read_bytes()).hexdigest()!="c143c1a1d3a5ca70196c9c7ee7f38779cf4457c9666dfdcd5d248747f1fc5c3c":
        raise ValueError("Oracle Python modificato")
    sys.path.insert(0,str(CI/"cemu-verified-runtime"))
    import launcher
    launcher.verify_patched_package=provider
    launcher.CEMU_SHA,launcher.MANIFEST_SHA=wanted
    spec=importlib.util.spec_from_file_location("strict_python",strict_path)
    strict=importlib.util.module_from_spec(spec);spec.loader.exec_module(strict)
    strict.self_test()
    ok=strict.run(a)
    result=json.loads((a.output/"summary.json").read_text())
    result["same_provider_run"]=a.provider_run
    (a.output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return ok
if __name__=="__main__":raise SystemExit(0 if main() else 1)
