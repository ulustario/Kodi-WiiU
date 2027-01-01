#!/usr/bin/env python3
"""Verify the exact new CR optimizer source and existing combined package proof."""
import hashlib,re,sys
from pathlib import Path
from apply_cr_patch import PATH,ORIGINAL_BLOB,PATCHED_BLOB,ORIGINAL_SHA,PATCHED_SHA,OLD,NEW,patch,sha
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"cemu-combined-sd-views"))
from verify_combined_package import verify as prior
def apply_diff(source,raw):
 old=source.splitlines(keepends=True)
 lines=raw.splitlines(keepends=True)
 found=[i for i,x in enumerate(lines) if x.startswith(b"--- ")]
 header=(b"--- a/"+PATH.encode()+b"\n",b"+++ b/"+PATH.encode()+b"\n")
 if len(found)!=1 or tuple(lines[found[0]:found[0]+2])!=header:raise ValueError("CR diff path mismatch")
 i=found[0]+2;pos=0;out=[]
 while i<len(lines):
  m=re.fullmatch(rb"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n",lines[i])
  if not m:raise ValueError("CR diff hunk mismatch")
  start=int(m[1])-1;old_count=int(m[2] or 1);new_start=int(m[3])-1;new_count=int(m[4] or 1)
  if start<pos or start>len(old):raise ValueError("CR diff range mismatch")
  out.extend(old[pos:start]);pos=start
  if new_start!=len(out):raise ValueError("CR diff offset mismatch")
  i+=1;a=b=0
  while i<len(lines) and not lines[i].startswith(b"@@ "):
   line=lines[i];i+=1
   if line[:1] not in (b" ",b"+",b"-"):raise ValueError("CR diff line mismatch")
   data=line[1:]
   if line[:1]!=b"+":
    if pos>=len(old) or old[pos]!=data:raise ValueError("CR diff context mismatch")
    pos+=1;a+=1
   if line[:1]!=b"-":out.append(data);b+=1
  if (a,b)!=(old_count,new_count):raise ValueError("CR diff count mismatch")
 out.extend(old[pos:]);return b"".join(out)
def verify(root):
 root=Path(root).resolve()
 binary,manifest=prior(root)
 proof=(root/"BUILD-PROOF.txt").read_text().splitlines()
 for file,key in (("apply_cr_patch.py","cr_applier_sha256"),("check_cr_logic.py","cr_logic_sha256")):
  expected=sha((ROOT/file).read_bytes())
  if sha((root/"build-inputs"/file).read_bytes())!=expected or proof.count(key+"="+expected)!=1:raise ValueError("CR input mismatch")
 for line in ("cr_original_blob="+ORIGINAL_BLOB,"cr_original_sha="+ORIGINAL_SHA,"cr_patched_sha="+PATCHED_SHA,PATCHED_BLOB+" "+PATH):
  if proof.count(line)!=1:raise ValueError("CR proof mismatch "+line)
 raw=(root/"Cemu-cr-preserve.patch").read_bytes()
 lines=raw.splitlines()
 if [x for x in lines if x.startswith(b"diff --git ")]!=[("diff --git a/"+PATH+" b/"+PATH).encode()]:raise ValueError("CR diff path mismatch")
 m=re.fullmatch(rb"index ([0-9a-f]{7,40})\.\.([0-9a-f]{7,40}) 100644",lines[1])
 if not m or not ORIGINAL_BLOB.startswith(m[1].decode()) or not PATCHED_BLOB.startswith(m[2].decode()):raise ValueError("CR diff blob mismatch")
 source=(root/"build-inputs/PPCRecompilerImlOptimizer.original.cpp").read_bytes()
 if apply_diff(source,raw)!=patch(source):raise ValueError("CR diff output mismatch")
 print("CEMU_CR_LIVEIN_PACKAGE_VERIFIED",binary,manifest)
 return binary,manifest
if __name__=="__main__":verify(Path(sys.argv[1]))
