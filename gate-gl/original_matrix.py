#!/usr/bin/env python3
"""Stage del TU MatrixGL originale; unica patch header provider Wii U."""
import argparse
import hashlib
from pathlib import Path
import subprocess

PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
PATHS=(
    "xbmc/rendering/MatrixGL.cpp","xbmc/rendering/MatrixGL.h",
    "xbmc/utils/TransformMatrix.h","xbmc/utils/ColorUtils.h",
    "xbmc/utils/Map.h","xbmc/utils/GlobalsHandling.h",
    "xbmc/ServiceBroker.h","xbmc/system_gl.h",
)
ANCHOR=b"#if defined(TARGET_LINUX)\n#include <GL/gl.h>"
REPLACEMENT=b"#if defined(TARGET_WIIU)\n#include <gl/gl.h>\n#elif defined(TARGET_LINUX)\n#include <GL/gl.h>"

def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args])

def stage(root,dest):
    if git(root,"rev-parse","HEAD").decode().strip()!=PIN:
        raise ValueError("Pin Kodi errato")
    original=[];staged=[]
    for path in PATHS:
        data=git(root,"show",PIN+":"+path)
        if (root/path).read_bytes()!=data:
            raise ValueError("Checkout modificato: "+path)
        original.append(hashlib.sha256(data).hexdigest()+"  "+path)
        if path=="xbmc/rendering/MatrixGL.cpp":
            # ServiceBroker.h crea XBMC_GLOBAL_REF pre-main; serve solo nel ramo NEON.
            old=b'#include "ServiceBroker.h"\n#include "utils/TransformMatrix.h"\n\n#if defined(HAS_NEON) && !defined(__LP64__)\n#include "utils/CPUInfo.h"'
            new=b'#include "utils/TransformMatrix.h"\n\n#if defined(HAS_NEON) && !defined(__LP64__)\n#include "ServiceBroker.h"\n#include "utils/CPUInfo.h"'
            if data.count(old)!=1:raise ValueError("Anchor include ServiceBroker inatteso")
            data=data.replace(old,new,1)
        if path=="xbmc/system_gl.h":
            if data.count(ANCHOR)!=1:raise ValueError("Anchor provider GL inatteso")
            data=data.replace(ANCHOR,REPLACEMENT,1)
        dst=dest/Path(path).relative_to("xbmc")
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(data)
        staged.append(hashlib.sha256(data).hexdigest()+"  "+str(dst.relative_to(dest)))
    return "\n".join(original)+"\n","\n".join(staged)+"\n"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("checkout",type=Path);parser.add_argument("dest",type=Path)
    parser.add_argument("original_manifest",type=Path);parser.add_argument("staged_manifest",type=Path)
    args=parser.parse_args()
    original,staged=stage(args.checkout,args.dest)
    args.original_manifest.write_text(original,encoding="ascii")
    args.staged_manifest.write_text(staged,encoding="ascii")
if __name__=="__main__":main()
