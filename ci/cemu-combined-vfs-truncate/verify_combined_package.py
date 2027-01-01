#!/usr/bin/env python3
"""Verify old qualified union plus exact actual source correction, fail closed."""
import hashlib
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

CI=Path(__file__).resolve().parents[1]
TRUNC=CI/"cemu-fsa-truncate-source"
CR=CI/"cemu-cr-livein-source"
PINS={
    TRUNC/"truncate.patch":"40826a7b22e5eabf00ed725c5696632020c10f8c91848b83a6fa2936de4959fd",
    TRUNC/"source-manifest.txt":"4030d8e75cce5b6eb0cffa7e1df546053c7a5d80d89eecdd39a5108b34222d4e",
    TRUNC/"host/run.py":"3880e092d36818169f3691ad0276b6ac07b631b91c23e863b769944d112e48dd",
    TRUNC/"host/test.cpp":"093f0ba6494f54e1b27aeecb10b159f8f06ce8d8ad9aa6e711fe199951cbd467",
    TRUNC/"host/Common/precompiled.h":"929b9b09e6e7393509877411c10a88ce840f7c834f8925005b9a28b126a21897",
    TRUNC/"CEMU-LICENSE.txt":"1f256ecad192880510e84ad60474eab7589218784b9a50bc7ceee34c2b91f1d5",
    CR/"apply_cr_patch.py":"9a7d63488db7d88c7840861f80e07e98804a70c2c6849e269ce2527b1a5abdd7",
    CR/"check_cr_logic.py":"79c7b9004de3a2b5cf2a74900aea812033e70ded85de72151bfffd3fdb83b670",
    CR/"verify_cr_package.py":"4e5ea94f872515432e18d7206744320e41eabe5e9a6c41be925b28fff83996d0",
    CI/"kodi-python-core-tss-cemu/gate.py":"c143c1a1d3a5ca70196c9c7ee7f38779cf4457c9666dfdcd5d248747f1fc5c3c",
    CI/"vfs-abi-cemu/gate.py":"e3e79835710c308ca474d24694a4566cd61c22955874401fca08bf6f8c7981cb",
}
OLD_PROVIDER=CI/"cemu-combined-sd-views/verify_combined_package.py"
OLD_BLOB="b4914ee1194d247409cb5167a659bdad4fdee916"
MARKER="CEMU_FSA_TRUNCATE_SOURCE_HOST PASS exact_filestream=1 exact_host_methods=3 shrink=31 extend=48 zero=1 cursor=1 eof=1 readonly=1 failed=1 notfile=1 identity=1"
EXPECT=[MARKER,MARKER,"CEMU_FSA_TRUNCATE_SOURCE_IDENTITY_PASS files=8 host_normal=1 host_ubsan=1"]
def sha(p):
    if p.is_symlink() or not p.is_file():raise ValueError("File richiesto: "+str(p))
    return hashlib.sha256(p.read_bytes()).hexdigest()
def old():
    raw=OLD_PROVIDER.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=OLD_BLOB:raise ValueError("Original combined verifier changed")
    spec=importlib.util.spec_from_file_location("old_combined_verifier",OLD_PROVIDER)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def check_pins():
    for p,want in PINS.items():
        if sha(p)!=want:raise ValueError("Input modificato: "+str(p))
    old().check_pins()
def verify_truncate(root):
    input_dir=root/"build-inputs"
    proof=(root/"BUILD-PROOF.txt").read_text().splitlines()
    actual=root/"Cemu-fsa-truncate.patch"
    checks={
        "truncate_patch_sha256":sha(TRUNC/"truncate.patch"),
        "truncate_manifest_sha256":sha(TRUNC/"source-manifest.txt"),
        "truncate_actual_diff_sha256":sha(actual),
        "truncate_host_proof_sha256":sha(root/"truncate-host-proof.txt"),
    }
    for k,v in checks.items():
        if proof.count(k+"="+v)!=1:raise ValueError("Provenienza truncate: "+k)
    for name in ("truncate.patch","source-manifest.txt"):
        if sha(input_dir/name)!=sha(TRUNC/name):raise ValueError("Input package: "+name)
    if sha(root/"LICENSE.Cemu.txt")!=sha(TRUNC/"CEMU-LICENSE.txt"):raise ValueError("Licenza originale non corrispondente")
    if (root/"truncate-host-proof.txt").read_text().splitlines()!=EXPECT:raise ValueError("Prova host non completa")
    rows=[line.split() for line in (TRUNC/"source-manifest.txt").read_text().splitlines()]
    names={r[0] for r in rows}
    if len(rows)!=8 or len(names)!=8:raise ValueError("Manifest truncate")
    original=input_dir/"truncate-original"
    if {str(x.relative_to(original)) for x in original.rglob("*") if x.is_file()}!=names:raise ValueError("Sorgenti truncate non esatti")
    # Independent application of pinned and actual generated diffs, full content comparison.
    for patch in (TRUNC/"truncate.patch",actual):
        with tempfile.TemporaryDirectory(prefix="verify-cemu-truncate-") as tmp:
            tree=Path(tmp)
            for path,before,after in rows:
                dst=tree/path;dst.parent.mkdir(parents=True,exist_ok=True)
                src=original/path
                if sha(src)!=before:raise ValueError("Originale truncate: "+path)
                shutil.copyfile(src,dst)
            paths=subprocess.check_output(["git","apply","--numstat",str(patch.resolve())],cwd=tree,text=True)
            if {r.split("\t")[2] for r in paths.splitlines()}!=names:raise ValueError("Percorsi diff non esatti")
            subprocess.run(["git","apply","--check",str(patch.resolve())],cwd=tree,check=True)
            subprocess.run(["git","apply",str(patch.resolve())],cwd=tree,check=True)
            if {str(x.relative_to(tree)) for x in tree.rglob("*") if x.is_file()}!=names:raise ValueError("Delta non autorizzato")
            for path,_,after in rows:
                f=tree/path
                if sha(f)!=after:raise ValueError("Patch truncate differente: "+path)
                raw=f.read_bytes();blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
                if proof.count(blob+" "+path)!=1:raise ValueError("Blob build non corrispondente: "+path)
            subprocess.run(["git","apply","--reverse","--check",str(patch.resolve())],cwd=tree,check=True)
def verify(root):
    check_pins()
    root=Path(root).resolve()
    sys.path.insert(0,str(CR))
    spec=importlib.util.spec_from_file_location("cr_source_verifier",CR/"verify_cr_package.py")
    cr=importlib.util.module_from_spec(spec);spec.loader.exec_module(cr)
    # Disambiguate identically named verifier modules in different directories.
    # This is exactly the original previously qualified verifier object.
    cr.prior=old().verify
    binary,manifest=cr.verify(root)
    verify_truncate(root)
    print("CEMU_COMBINED_VFS_TRUNCATE_PACKAGE_VERIFIED",binary,manifest)
    return binary,manifest
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="--check-pins":check_pins()
    else:verify(Path(sys.argv[1]))
