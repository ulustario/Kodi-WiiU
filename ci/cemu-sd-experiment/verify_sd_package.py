#!/usr/bin/env python3
"""Verifica package sperimentale trap/clear/FS senza sostituire i verificatori precedenti."""
import hashlib,re,sys
from pathlib import Path
from apply_fs_patch import PATH,ORIGINAL_BLOB,PATCHED_BLOB,ORIGINAL_SHA,PATCHED_SHA,PATCH_SHA,apply_text,blob
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"cemu-clear-experiment"))
import verify_clear_package as clear
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(root):
    root=Path(root).resolve()
    binary,manifest=clear.verify(root)
    proof=(root/"BUILD-PROOF.txt").read_text().splitlines()
    for file,key in (("sd-fsunmount.patch","fs_patch_sha256"),("apply_fs_patch.py","fs_applier_sha256")):
        expected=sha(ROOT/file)
        if file=="sd-fsunmount.patch" and expected!=PATCH_SHA:raise ValueError("Diff FS locale non valido")
        if sha(root/"build-inputs"/file)!=expected or proof.count(key+"="+expected)!=1:
            raise ValueError("Input FS non corrispondente: "+file)
    for line in ("fs_original_blob="+ORIGINAL_BLOB,"fs_original_sha="+ORIGINAL_SHA,
                 "fs_patched_sha="+PATCHED_SHA,PATCHED_BLOB+" "+PATH):
        if proof.count(line)!=1:raise ValueError("Provenienza FS non valida: "+line)
    raw=(root/"Cemu-sd-unmount.patch").read_bytes()
    lines=raw.splitlines();prefix=("diff --git a/"+PATH+" b/"+PATH).encode()
    if [x for x in lines if x.startswith(b"diff --git ")]!=[prefix]:
        raise ValueError("Percorso diff FS non valido")
    match=re.fullmatch(rb"index ([0-9a-f]{7,40})\.\.([0-9a-f]{7,40}) 100644",lines[1])
    if not match or not ORIGINAL_BLOB.startswith(match[1].decode()) or not PATCHED_BLOB.startswith(match[2].decode()):
        raise ValueError("Indici blob FS non validi")
    # Sorgente originale MPL incluso per verifica indipendente dei due diff (raggruppamento hunk differente ammesso solo se produce byte identici).
    original=root/"build-inputs"/"coreinit_FS.original.cpp"
    source=original.read_bytes()
    if sha(original)!=ORIGINAL_SHA or blob(source)!=ORIGINAL_BLOB:
        raise ValueError("Sorgente originale FS non corrispondente")
    if apply_text(source,raw)!=apply_text(source,(ROOT/"sd-fsunmount.patch").read_bytes()):
        raise ValueError("Contenuto diff FS non corrispondente")
    print("CEMU_SD_PACKAGE_VERIFIED",binary,manifest)
    return binary,manifest
if __name__=="__main__":verify(Path(sys.argv[1]))
