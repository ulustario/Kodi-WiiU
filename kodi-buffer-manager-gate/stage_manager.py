#!/usr/bin/env python3
"""Stage SysMem/pool/manager originale completo; logger reale già provato."""
import argparse
import hashlib
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
SRC="xbmc/cores/VideoPlayer/Buffers/VideoBuffer.cpp"
SHA="3b9edd5cff3a85a0df41f1d30f5fe93cd4373ea5"
PRIOR={
    "kodi-buffer-gate/stage_original.py":"f7b2af869c78c5c89ba81971e5984c01bfd46b68",
    "kodi-clog-gate/stage_clog.py":"ee0c376defd8b6b61d65d48b0405b5a6ca82cb27",
    "kodi-clog-gate/source/wiiu_platform_log_chunked.cpp":"66f52afd5ace6dfddd78206309e19d83af2d82e8",
}
def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
def stage(raw,prior):
    ls=raw.splitlines(keepends=True)
    old=b"".join(ls[:8])+b'\n#include "cores/VideoPlayer/Buffers/VideoBuffer.h"\n#include <string.h>\n#include <utility>\n'+b"".join(ls[20:174])+b"\n"
    if prior!=old:raise ValueError("Stage VideoBuffer precedente non identico")
    methods=ls[175:478]
    if len(methods)!=303 or methods[0].strip()!=b"CVideoBufferSysMem::CVideoBufferSysMem(IVideoBufferPool &pool, int id, AVPixelFormat format, int size)" or methods[-1].strip()!=b"}":
        raise ValueError("Range SysMem e manager non corrispondente")
    raw_methods=b"".join(methods)
    # Soli include adattati al medesimo CLog core originale del gate.
    return prior+b'\n#include "kodi_clog_original.h"\n#include <mutex>\n'+raw_methods+b"\n",raw_methods
def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("stage",type=Path)
    a=p.parse_args();src=a.source.resolve();out=a.stage.resolve()
    rev=subprocess.check_output(["git","-c","safe.directory="+str(src),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=PIN:raise ValueError("Kodi source non corrispondente")
    raw=(src/SRC).read_bytes()
    if git_blob(raw)!=SHA:raise ValueError("Blob VideoBuffer non corrispondente")
    for path,sha in PRIOR.items():
        if git_blob((ROOT/path).read_bytes())!=sha:raise ValueError("Blob precedente non corrispondente "+path)
    p=out/"kodi_original_buffer.cpp"
    new,methods=stage(raw,p.read_bytes());p.write_bytes(new)
    lines=["source="+PIN,f"blob {SHA} {SRC}"]+[f"prior {h} {k}" for k,h in PRIOR.items()]
    lines += ["exact VideoBuffer.cpp lines176-478 sha256="+hashlib.sha256(methods).hexdigest(),
              "stage complete methods sha256="+hashlib.sha256(new).hexdigest(),
              "Original complete SysMem/Pool/Manager methods, prior base copy/ref bodies unchanged; actual CLog gate."]
    (out/"buffer-manager-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_BUFFER_MANAGER_SOURCE_STAGE_PASS")
if __name__=="__main__":
    main()
