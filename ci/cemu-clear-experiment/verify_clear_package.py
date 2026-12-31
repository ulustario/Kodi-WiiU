#!/usr/bin/env python3
"""Verifica package sperimentale combinato; mantiene intera verifica trap."""
import hashlib
from pathlib import Path
import re
import sys
from apply_clear_patch import PATH,ORIGINAL_BLOB,PATCHED_BLOB
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"cemu-patched"))
import verify_package as trap_verify
HUNK_SHA="ec47ec5257cd0c8aad112f61b79621d44a213cbafa19f377d60c59a0542cc80f"

def verify(root):
    root=Path(root).resolve()
    sha=trap_verify.verify(root)
    proof=(root/"BUILD-PROOF.txt").read_text().splitlines()
    for file,key in (("apply_clear_patch.py","clear_patch_sha256"),("check_clear_logic.py","clear_logic_sha256")):
        expected=trap_verify.digest(ROOT/file)
        if trap_verify.digest(root/"build-inputs"/file)!=expected or proof.count(key+"="+expected)!=1:
            raise ValueError("Input sperimentale non corrispondente: "+file)
    for line in ("clear_original_blob="+ORIGINAL_BLOB,PATCHED_BLOB+" "+PATH):
        if proof.count(line)!=1:raise ValueError("Provenienza clear non valida: "+line)
    raw=(root/"Cemu-linear-clear-readback.patch").read_bytes()
    lines=raw.splitlines()
    prefix=("diff --git a/"+PATH+" b/"+PATH).encode()
    if [line for line in lines if line.startswith(b"diff --git ")]!=[prefix]:
        raise ValueError("Patch clear modifica percorsi inattesi")
    match=re.fullmatch(rb"index ([0-9a-f]{7,40})\.\.([0-9a-f]{7,40}) 100644",lines[1])
    if not match or not ORIGINAL_BLOB.startswith(match[1].decode()) or not PATCHED_BLOB.startswith(match[2].decode()):
        raise ValueError("Indici blob clear non validi")
    hunks=raw[raw.index(b"@@ "):]
    body=b"\n".join(line for line in hunks.split(b"\n") if not line.startswith(b"@@ "))
    if len([line for line in lines if line.startswith(b"@@ ")])!=2 or hashlib.sha256(body).hexdigest()!=HUNK_SHA:
        raise ValueError("Contenuto diff clear non corrispondente")
    manifest=trap_verify.digest(root/"SHA256SUMS")
    print("CEMU_CLEAR_PACKAGE_VERIFIED",sha,manifest)
    return sha,manifest

if __name__=="__main__":
    verify(Path(sys.argv[1]))
