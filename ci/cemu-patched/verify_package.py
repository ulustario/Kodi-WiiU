#!/usr/bin/env python3
"""Controlla package Cemu sperimentale; no profili utente, firmware o cache MLC."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import sys
from apply_trap_patch import COMMIT

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def verify(root):
    root=root.resolve()
    forbidden={"portable","mlc01","shaderCache","settings.xml","keys.txt"}
    manifest=root/"SHA256SUMS"
    expected={}
    for line in manifest.read_text().splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  \./(.+)",line)
        if not m:
            raise ValueError("Manifesto non valido")
        sha,name=m.groups()
        p=PurePosixPath(name)
        if p.is_absolute() or ".." in p.parts or name in expected or any(n in forbidden for n in p.parts):
            raise ValueError("Percorso manifesto non valido")
        expected[name]=sha
    actual={}
    total=0
    for p in root.rglob("*"):
        rel=p.relative_to(root).as_posix()
        if p.is_symlink() or any(n in forbidden for n in p.relative_to(root).parts):
            raise ValueError("Package non isolato/collegamento non ammesso")
        if p.is_file() and p!=manifest:
            actual[rel]=digest(p)
            total+=p.stat().st_size
    if actual!=expected or total>=157286400:
        raise ValueError("Contenuto/limite package non corrispondente")
    proof=(root/"BUILD-PROOF.txt").read_text().splitlines()
    patch_hash=digest(Path(__file__).with_name("apply_trap_patch.py"))
    shim_hash=digest(Path(__file__).with_name("cmake")/"Findhidapi.cmake")
    glslang_hash=digest(Path(__file__).with_name("cmake")/"Findglslang.cmake")
    if actual.get("build-inputs/Findhidapi.cmake")!=shim_hash or actual.get("build-inputs/Findglslang.cmake")!=glslang_hash:
        raise ValueError("Moduli CMake sistema non corrispondenti")
    for line in ("source="+COMMIT, "patch_sha256="+patch_hash, "hidapi_find_module_sha256="+shim_hash, "glslang_find_module_sha256="+glslang_hash,
                 "8959e247efc227d7549ff1464a635a841af71f49 src/Cafe/HW/Espresso/Interpreter/PPCInterpreterImpl.cpp",
                 "2f3e5349d18b17d4556641f50a2b89dc3db4871e src/Cafe/HW/Espresso/Interpreter/PPCInterpreterOPC.hpp",
                 "build_type=MinSizeRel"):
        if proof.count(line)!=1:
            raise ValueError("Provenienza patch/build non corrispondente: "+line)
    data=(root/"Cemu").read_bytes()[:20]
    if data[:6]!=b"\x7fELF\x02\x01" or data[18:20]!=b"\x3e\x00":
        raise ValueError("Cemu ELF64 little-endian x86-64 non valido")
    print("CEMU_PATCHED_PACKAGE_VERIFIED",actual["Cemu"],"bytes",total)
    return actual["Cemu"]

if __name__=="__main__":
    verify(Path(sys.argv[1]))
