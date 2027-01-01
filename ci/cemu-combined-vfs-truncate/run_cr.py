#!/usr/bin/env python3
"""Reuse unchanged original CR oracle and dependency check on same-run provider."""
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
SOURCE="501e174ed6dd862093a85a9927eb77c83376e7fd"
RPX_SHA="db2b779211961a2e4c16d20e01e8332ba98a97c672d4782461205857d96e7266"
RPX_BYTES=52384
TITLE="ffffffff2969f7e9"
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--provider-run",type=int,required=True)
    p.add_argument("--package",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--artifact",type=Path);p.add_argument("--mode",choices=("jit","interp"))
    p.add_argument("--install-only",action="store_true")
    p.add_argument("--cemu-sha",required=True);p.add_argument("--manifest-sha",required=True)
    a=p.parse_args()
    wanted=(a.cemu_sha,a.manifest_sha)
    if not all(re.fullmatch(r"[a-f0-9]{64}",v) for v in wanted) or str(a.provider_run)!=os.environ.get("GITHUB_RUN_ID"):
        raise ValueError("Provider della stessa build richiesto")
    if verify(a.package)!=wanted:raise ValueError("Provider non corrispondente")
    strict_path=CI/"cr-preserve/run.py";raw=strict_path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!="97aec994fc28ac9f9c7f9f4fda0e2db44d6b50a3":
        raise ValueError("Oracle CR modificato")
    spec=importlib.util.spec_from_file_location("strict_cr",strict_path)
    strict=importlib.util.module_from_spec(spec);spec.loader.exec_module(strict)
    strict.BINARY,strict.MANIFEST=wanted
    strict.verify=verify
    sys.argv=[str(strict_path),"--package",str(a.package),"--output",str(a.output)]
    if a.install_only:
        sys.argv+=["--install-only"]
        return strict.main()
    if not a.artifact or not a.mode:p.error("artifact e modalità richiesti")
    actual_sha,title=strict.artifact(a.artifact,SOURCE)
    if actual_sha!=RPX_SHA or title!=TITLE or (a.artifact/"cr-preserve.rpx").stat().st_size!=RPX_BYTES:
        raise ValueError("RPX CR non corrispondente")
    sys.argv+=["--artifact",str(a.artifact),"--source",SOURCE,"--mode",a.mode]
    rc=strict.main()
    summary=a.output/"summary.json"
    result=json.loads(summary.read_text());result["same_provider_run"]=a.provider_run
    summary.write_text(json.dumps(result,indent=2))
    return rc
if __name__=="__main__":raise SystemExit(main())
