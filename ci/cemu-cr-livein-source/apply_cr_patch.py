#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Conservative CR liveness at an uncertain successor, exact Cemu source."""
import argparse,hashlib,subprocess
from pathlib import Path
COMMIT="a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98"
PATH="src/Cafe/HW/Espresso/Recompiler/PPCRecompilerImlOptimizer.cpp"
ORIGINAL_BLOB="45e27664179ff99440873576a6e099924f431772"
PATCHED_BLOB="a16e08566eeea97919df8825bd60f55a44dbd5c8"
ORIGINAL_SHA="3ceb89d9449f3256f205f71227e971d23def7929bcefda5007ebf26953a6dcd9"
PATCHED_SHA="6784f8828d344cc402e22d40aed50017fd94a43b9132c1d10fb2d9b1e0568463"
OLD=b"return 7; // for more complex functions we assume that CR is not passed on"
NEW=b"return 0; // uncertain successor: preserve all incoming CR bits"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def patch(raw):
 if sha(raw)!=ORIGINAL_SHA or blob(raw)!=ORIGINAL_BLOB or raw.count(OLD)!=1:raise ValueError("Original optimizer mismatch")
 result=raw.replace(OLD,NEW)
 if sha(result)!=PATCHED_SHA or blob(result)!=PATCHED_BLOB:raise ValueError("Patched optimizer mismatch")
 return result
def reverse(raw):
 if sha(raw)!=PATCHED_SHA or blob(raw)!=PATCHED_BLOB or raw.count(NEW)!=1:raise ValueError("Patched optimizer mismatch")
 result=raw.replace(NEW,OLD)
 if patch(result)!=raw:raise ValueError("Optimizer reverse mismatch")
 return result
def main():
 a=argparse.ArgumentParser();a.add_argument("source",type=Path);a.add_argument("--check",action="store_true");a=a.parse_args()
 root=a.source.resolve();path=root/PATH
 assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==COMMIT
 before=path.read_bytes();after=patch(before)
 if not a.check:path.write_bytes(after);assert reverse(path.read_bytes())==before
 print("CEMU_CR_LIVEIN_PATCH_"+("CHECKED" if a.check else "APPLIED"),ORIGINAL_BLOB,PATCHED_BLOB)
if __name__=="__main__":main()
