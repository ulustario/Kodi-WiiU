#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Correzione diagnostica FSUnmount canonico, sorgente Cemu fissato e diff esatto."""
import argparse,hashlib,re,subprocess
from pathlib import Path
COMMIT="a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98"
PATH="src/Cafe/OS/libs/coreinit/coreinit_FS.cpp"
ORIGINAL_BLOB="0fc8912f290518c83a9514b4748a73071d36c40c"
PATCHED_BLOB="59b3c602a58f490b73e4797ac9cbc0e2ec9ef526"
ORIGINAL_SHA="0a93e7268e05957233adec482801ff9fde7ca8de785cc34f76bf730d0eb1e815"
PATCHED_SHA="3f3a9cfbbe1dd818a18ef74f60f11b3ecd42c8e64348bb597d617268b78c1f1f"
PATCH_SHA="54a4224125359babdcd0d11fec96994bc95ed196dc8e5b488a05eabbf19b1cda"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def apply_text(original,diff):
    """Applica in memoria esattamente il singolo file, con contesti e conteggi verificati."""
    old=original.splitlines(keepends=True)
    lines=diff.splitlines(keepends=True)
    header=(b"--- a/"+PATH.encode()+b"\n",b"+++ b/"+PATH.encode()+b"\n")
    found=[i for i,line in enumerate(lines) if line.startswith(b"--- ")]
    if len(found)!=1 or tuple(lines[found[0]:found[0]+2])!=header:
        raise ValueError("Percorso diff FS non valido")
    i=found[0]+2;pos=0;out=[]
    while i<len(lines):
        match=re.fullmatch(rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n",lines[i])
        if not match:raise ValueError("Header hunk FS non valido")
        start=int(match[1])-1;old_count=int(match[2] or 1)
        new_start=int(match[3])-1;new_count=int(match[4] or 1)
        if start<pos or start>len(old):raise ValueError("Intervallo hunk FS non valido")
        out.extend(old[pos:start]);pos=start
        if new_start!=len(out):raise ValueError("Posizione nuovo hunk FS non valida")
        i+=1;a=b=0
        while i<len(lines) and not lines[i].startswith(b"@@ "):
            line=lines[i];i+=1
            if line[:1] not in (b" ",b"+",b"-"):raise ValueError("Riga hunk FS non valida")
            data=line[1:]
            if line[:1]!=b"+":
                if pos>=len(old) or old[pos]!=data:raise ValueError("Contesto hunk FS non valido")
                pos+=1;a+=1
            if line[:1]!=b"-":out.append(data);b+=1
        if (a,b)!=(old_count,new_count):raise ValueError("Conteggio hunk FS non valido")
    out.extend(old[pos:])
    result=b"".join(out)
    if sha(result)!=PATCHED_SHA or blob(result)!=PATCHED_BLOB:
        raise ValueError("Risultato diff FS non valido")
    return result
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path);parser.add_argument("--check",action="store_true")
    args=parser.parse_args();src=args.source.resolve()
    git=["git","-C",str(src)]
    if subprocess.check_output(git+["rev-parse","HEAD"],text=True).strip()!=COMMIT:
        raise ValueError("Pin Cemu non valido")
    source=(src/PATH).read_bytes()
    if sha(source)!=ORIGINAL_SHA or blob(source)!=ORIGINAL_BLOB:
        raise ValueError("Sorgente FS non valido")
    patch=Path(__file__).with_name("sd-fsunmount.patch").resolve()
    if sha(patch.read_bytes())!=PATCH_SHA:raise ValueError("Diff FS non valido")
    expected=apply_text(source,patch.read_bytes())
    subprocess.run(git+["apply","--check",str(patch)],check=True)
    if not args.check:
        subprocess.run(git+["apply",str(patch)],check=True)
        changed=(src/PATH).read_bytes()
        if changed!=expected or sha(changed)!=PATCHED_SHA or blob(changed)!=PATCHED_BLOB:
            raise ValueError("Risultato patch FS non valido")
        subprocess.run(git+["apply","--reverse","--check",str(patch)],check=True)
    print("CEMU_SD_UNMOUNT_PATCH_"+("CHECKED" if args.check else "APPLIED"),ORIGINAL_BLOB,PATCHED_BLOB)
if __name__=="__main__":main()
