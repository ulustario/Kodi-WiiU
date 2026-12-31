#!/usr/bin/env python3
"""Staging di metodi GraphicContext originali senza servizi applicativi simulati."""
import hashlib
from pathlib import Path
import subprocess
import sys
# Unico ABI CCriticalSection nativo: riuso il provider OSMutex già collaudato.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"kodi-critical-gate"))
import stage_critical

PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
  "xbmc/windowing/GraphicContext.cpp": "e3300e925c5390e317bca9151c30551a3530379b",
  "xbmc/windowing/GraphicContext.h": "0c5201f1e7f3161e1fddd378d7788e10025e21fd",
  "xbmc/windowing/Resolution.cpp": "951ec08035377903a180764bdd9c6c973986961a",
  "xbmc/windowing/Resolution.h": "0edf0ffe81b8ff6eb577f603fe79ef1f52b223a7",
  "xbmc/rendering/RenderSystem.h": "334b74b4f868d5997d3d9cd28851a4fc898c4612",
  "xbmc/rendering/RenderSystemTypes.h": "c81818316e84a890f0ef3199af3f0a4809188446",
  "xbmc/threads/CriticalSection.h": "5aaf8aa5892f110cce2415bb5525fd647beeecd9",
  "xbmc/threads/Lockables.h": "18509b14d8cc5393eb2288f018214a7125b8bf25",
  "xbmc/platform/posix/threads/RecursiveMutex.h": "eed0fb2d6a36b4fa334c9c9f333e630d334e1058",
  "xbmc/platform/posix/threads/RecursiveMutex.cpp": "19a940e518bca78d3669c63460db21e95e63d647",
  "xbmc/utils/Geometry.h": "ba79b851e46634ee65cc6243443ac5fefcc3c2a1",
  "xbmc/utils/TransformMatrix.h": "a9bf8fdc743312ae4c5582240bc7cc7bcb0ff4eb",
  "xbmc/utils/ColorUtils.h": "79c92e2db4b1b287041ad4f5e78e00806b1b4623",
  "xbmc/utils/Map.h": "17af54548f6d028dc168eeb8b3c8076af278f5cd"
}
# Intervalli inclusivi, verificati sul blob originale fissato.
RANGES={
 "xbmc/windowing/GraphicContext.cpp": ((32,164),(758,781),(881,924)),
 "xbmc/windowing/Resolution.cpp": ((33,69),),
}

def hashline(data,path):
    return hashlib.sha256(data).hexdigest()+"  "+path+"\n"

def exact_replace(data,old,new):
    if data.count(old)!=1:
        raise ValueError("Ancora inattesa")
    return data.replace(old,new,1)

def stage(kodi,destination,original_manifest,staged_manifest):
    if subprocess.check_output(["git","-C",str(kodi),"rev-parse","HEAD"]).decode().strip()!=PIN:
        raise ValueError("Pin Kodi inatteso")
    original=[];staged=[]
    for path,blob in BLOBS.items():
        raw=(kodi/path).read_bytes()
        if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=blob:
            raise ValueError("Blob originale inatteso: "+path)
        original.append(hashline(raw,path))
        data=raw
        if path in RANGES:
            lines=raw.splitlines(keepends=True)
            data=b"".join(lines[:7])+b"\n"
            header=Path(path).with_suffix(".h").name
            data+=('#include "'+header+'"\n\n').encode()
            for a,b in RANGES[path]:
                data+=('#line '+str(a)+' "'+path+'"\n').encode()+b"".join(lines[a-1:b])+b"\n"
        elif path=="xbmc/windowing/GraphicContext.h":
            # Include destinati ai client; il sottoinsieme non invoca servizi.
            # Nessun membro/dichiarazione della classe modificato.
            data=exact_replace(data,b'#include "ServiceBroker.h"\n#include "WinSystem.h"\n',
                                  b'// Include dei client omessi nel gate autonomo.\n')
        elif path=="xbmc/threads/CriticalSection.h":
            data=stage_critical.adapt(path,raw)
        elif path=="xbmc/platform/posix/threads/RecursiveMutex.cpp":
            # Stessa guard già verificata dal gate VideoBuffer: WUT/newlib
            # non espone PTHREAD_PRIO_INHERIT né pthread_mutexattr_setprotocol.
            data=exact_replace(data,b"#if !defined(TARGET_ANDROID)\n",
                                  b"#if !defined(TARGET_ANDROID) && !defined(__WIIU__)\n")
        relative=path.removeprefix("xbmc/")
        target=destination/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
        staged.append(hashline(data,relative))
    # Lo stesso identico header provider del gate CriticalSection verificato.
    provider=(Path(__file__).resolve().parents[1]/"kodi-critical-gate/source/wiiu_recursive_mutex.h").read_bytes()
    if hashlib.sha256(provider).hexdigest()!="9273086986f7217132d415c16483a11acca1d72cd2f7fca71b9e3c6a12bd2658":
        raise ValueError("Provider OSMutex inatteso")
    (destination/"wiiu_recursive_mutex.h").write_bytes(provider)
    staged.append(hashline(provider,"wiiu_recursive_mutex.h"))
    original_manifest.write_text("".join(original))
    staged_manifest.write_text("".join(staged))
    print("KODI_GRAPHIC_CONTEXT_ORIGINAL_STAGE_PASS (solo sottoinsieme)")

if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("Uso: original_graphic_context.py KODI OUT ORIGINAL_SHA STAGED_SHA")
    stage(*(Path(x) for x in sys.argv[1:]))
