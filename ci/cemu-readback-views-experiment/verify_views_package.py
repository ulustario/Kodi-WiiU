#!/usr/bin/env python3
"""Verify the exact combined prior package plus the narrow staging correction."""
import hashlib,re,sys
from pathlib import Path
from apply_readback_views_patch import PATH,ORIGINAL_BLOB,PATCHED_BLOB
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"cemu-clear-experiment"))
import verify_clear_package as clear
HUNK_SHA="919044c133195561ed3b32351fa8354fa362e2f685dd5e01aab4a73ae76bd473"
def verify(root):
    root=Path(root).resolve()
    binary,manifest=clear.verify(root)
    proof=(root/"BUILD-PROOF.txt").read_text().splitlines()
    for file,key in (("apply_readback_views_patch.py","readback_patch_sha256"),("check_readback_views_logic.py","readback_logic_sha256")):
        expected=hashlib.sha256((ROOT/file).read_bytes()).hexdigest()
        if hashlib.sha256((root/"build-inputs"/file).read_bytes()).hexdigest()!=expected or proof.count(key+"="+expected)!=1:
            raise ValueError("Input staging non corrispondente: "+file)
    for line in ("readback_original_blob="+ORIGINAL_BLOB,PATCHED_BLOB+" "+PATH):
        if proof.count(line)!=1:raise ValueError("Provenienza staging non valida: "+line)
    raw=(root/"Cemu-aligned-views-staging-readback.patch").read_bytes()
    lines=raw.splitlines();prefix=("diff --git a/"+PATH+" b/"+PATH).encode()
    if [line for line in lines if line.startswith(b"diff --git ")]!=[prefix]:
        raise ValueError("Percorso staging non corrispondente")
    match=re.fullmatch(rb"index ([0-9a-f]{7,40})\.\.([0-9a-f]{7,40}) 100644",lines[1])
    if not match or not ORIGINAL_BLOB.startswith(match[1].decode()) or not PATCHED_BLOB.startswith(match[2].decode()):
        raise ValueError("Indici blob staging non validi")
    hunks=raw[raw.index(b"@@ "):]
    body=b"\n".join(line for line in hunks.split(b"\n") if not line.startswith(b"@@ "))
    if len([line for line in lines if line.startswith(b"@@ ")])!=2 or hashlib.sha256(body).hexdigest()!=HUNK_SHA:
        raise ValueError("Contenuto diff staging non corrispondente")
    print("CEMU_READBACK_VIEWS_PACKAGE_VERIFIED",binary,manifest)
    return binary,manifest
if __name__=="__main__":verify(Path(sys.argv[1]))
