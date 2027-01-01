#!/usr/bin/env python3
"""Verify immutable provider from the successful build + CPU probe jobs of a failed harness campaign."""
import hashlib,json,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-readback-experiment"))
from verify_readback_package import verify
RUN=53140452124
SOURCE="fb7181cc1bc3b4ae25473e5e04ca8b8557dffb97"
ARTIFACT=18402521060
ZIP="f204ca3d5cc51fb1682aa9bf059a791bd79296fb85111826410fa745962b2d37"
BINARY="1b20efb44f11b0a03019ebaaf01369ffe744e18fcc4dca73b41eb11052b369f8"
MANIFEST="24d40c7cd28cf236d2354dffe4db51f41a71471732bb3fcb33961d78c0e6e387"
JOBS={"build":164556779060,"emulator (jit)":164559706336,"emulator (interp)":164559706364}
def verify_external(package,proof_dir):
    proof_dir=Path(proof_dir)
    run=json.loads((proof_dir/"provider-run.json").read_text())
    if (run.get("id"),run.get("head_sha"),run.get("status"),run.get("conclusion"))!=(RUN,SOURCE,"completed","failure"):
        raise ValueError("Campagna provider esterna non corrispondente")
    artifacts=json.loads((proof_dir/"provider-artifacts.json").read_text())
    entries=[x for x in artifacts.get("artifacts",[]) if x.get("id")==ARTIFACT]
    if len(entries)!=1:raise ValueError("Package provider non univoco")
    a=entries[0]
    if (a.get("name"),a.get("digest"),a.get("expired"))!=("cemu-trap-clear-readback-experiment-package","sha256:"+ZIP,False):
        raise ValueError("Package esterno non corrispondente")
    if (a.get("workflow_run") or {}).get("id")!=RUN or (a.get("workflow_run") or {}).get("head_sha")!=SOURCE:raise ValueError("Provenienza package incoerente")
    jobs=json.loads((proof_dir/"provider-jobs.json").read_text())
    for name,jid in JOBS.items():
        matches=[j for j in jobs.get("jobs",[]) if j.get("name")==name and j.get("id")==jid]
        if len(matches)!=1 or matches[0].get("status")!="completed" or matches[0].get("conclusion")!="success" or matches[0].get("head_sha")!=SOURCE or matches[0].get("run_id")!=RUN:
            raise ValueError("Build/prova CPU provider non riuscita: "+name)
    actual=verify(package)
    if actual!=(BINARY,MANIFEST):raise ValueError("Binary/manifest provider non corrispondente")
    return actual
if __name__=="__main__":verify_external(Path(sys.argv[1]),Path(sys.argv[2]))
