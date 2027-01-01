#!/usr/bin/env python3
"""Esegue l'oracolo hidden immutabile con il candidato Cemu della stessa build."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
from verify_sd_package import verify
CI=Path(__file__).resolve().parents[1]
PINS={
 CI/"cemu-verified-runtime"/"launcher.py":"377ce16919dbc5c7e5fe3faf7d8e4f359574fc42",
 CI/"gl-render-hidden-verified"/"gate.py":"93034ef166b12053dab44518b66fda49596bb585"
}
def blob(path):
    raw=path.read_bytes()
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--package",type=Path,required=True)
    parser.add_argument("--artifact",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--binary-sha",required=True)
    parser.add_argument("--manifest-sha",required=True)
    parser.add_argument("--provider-run",type=int,required=True)
    args=parser.parse_args()
    for path,sha in PINS.items():
        if blob(path)!=sha:raise ValueError("Launcher/oracolo storico modificato: "+str(path))
    if not re.fullmatch(r"[0-9a-f]{64}",args.binary_sha) or not re.fullmatch(r"[0-9a-f]{64}",args.manifest_sha):
        raise ValueError("Pin artefatto Cemu non valido")
    if str(args.provider_run)!=os.environ.get("GITHUB_RUN_ID"):
        raise ValueError("Il provider deve provenire dalla stessa build verificata")
    expected=(args.binary_sha,args.manifest_sha)
    def verify_candidate(package):
        actual=verify(package)
        if actual!=expected:raise ValueError("Package non corrispondente agli output della build")
        return actual
    verify_candidate(args.package)
    # Riusa integralmente il launcher condiviso; sostituisce solo il
    # convalidatore in questo processo isolato con la verifica combinata
    # e gli SHA espliciti del job build. Nessun bypass o modifica persistente.
    sys.path.insert(0,str(CI/"cemu-verified-runtime"))
    import launcher
    launcher.verify_patched_package=verify_candidate
    spec=importlib.util.spec_from_file_location("strict_hidden",CI/"gl-render-hidden-verified"/"gate.py")
    strict=importlib.util.module_from_spec(spec);spec.loader.exec_module(strict)
    strict.PATCHED_BINARY_SHA,strict.PATCHED_MANIFEST_SHA=expected
    strict.PATCHED_REFERENCE_RUN=args.provider_run
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/"provider-proof.json").write_text(json.dumps({
        "experiment":"trap+linear-clear-base-readback+canonical-sd-unmount", "provider_run":args.provider_run,
        "cemu_sha256":args.binary_sha,"manifest_sha256":args.manifest_sha,
        "guest_source":strict.SOURCE,"guest_rpx_sha256":strict.RPX_SHA,
        "launcher_blob":PINS[CI/"cemu-verified-runtime"/"launcher.py"],
        "strict_oracle_blob":PINS[CI/"gl-render-hidden-verified"/"gate.py"]},indent=2))
    sys.argv=[str(CI/"gl-render-hidden-verified"/"gate.py"),
        "--package",str(args.package),"--artifact",str(args.artifact),"--output",str(args.output),
        "--source",strict.SOURCE,"--rpx-sha",strict.RPX_SHA]
    strict.main()

if __name__=="__main__":main()
