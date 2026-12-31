#!/usr/bin/env python3
"""Stage esatto CCriticalSection/CountingLockable con confine OSMutex Wii U."""
from pathlib import Path
import hashlib,sys,subprocess
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
 "xbmc/threads/CriticalSection.h":"5aaf8aa5892f110cce2415bb5525fd647beeecd9",
 "xbmc/threads/Lockables.h":"18509b14d8cc5393eb2288f018214a7125b8bf25",
 "xbmc/platform/posix/threads/RecursiveMutex.h":"eed0fb2d6a36b4fa334c9c9f333e630d334e1058",
 "xbmc/platform/posix/threads/RecursiveMutex.cpp":"19a940e518bca78d3669c63460db21e95e63d647"
}
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def adapt(path,data):
    if blob(data)!=BLOBS[path]:raise ValueError("Blob originale inatteso "+path)
    if path=="xbmc/threads/CriticalSection.h":
        old=b"#if defined(TARGET_POSIX)\n"
        new=b"""#if defined(__WIIU__)
#include "wiiu_recursive_mutex.h"

class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CWiiURecursiveMutex>
{
};

#elif defined(TARGET_POSIX)
"""
        if data.count(old)!=1:raise ValueError("Ancora piattaforma inattesa")
        data=data.replace(old,new,1)
    return data
def stage(src,output,proof):
    lines=[]
    for p,sha in BLOBS.items():
        raw=(src/p).read_bytes();new=adapt(p,raw)
        dst=output/p.removeprefix("xbmc/");dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(new)
        lines.append(f"original blob {sha} {p}")
        lines.append(f"staged SHA256 {hashlib.sha256(new).hexdigest()} {dst.relative_to(output)}")
    proof.write_text("\n".join(lines)+"\n")
    print("KODI_CRITICAL_SOURCE_STAGE_PASS")
def main(src,output,proof):
    head=subprocess.check_output(["git","-c","safe.directory="+str(src.resolve()),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if head!=PIN:raise ValueError("Pin Kodi inatteso")
    stage(src,output,proof)
if __name__=="__main__":main(*(Path(x) for x in sys.argv[1:]))
