#!/usr/bin/env python3
"""Gate of original Kodi buffer methods; no method bodies changed."""
import argparse
import hashlib
from pathlib import Path
import subprocess

PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
    "xbmc/cores/VideoPlayer/Buffers/VideoBuffer.h": "db6b5d742f8dfafef9f24519ed490d5c694c54e0",
    "xbmc/cores/VideoPlayer/Buffers/VideoBuffer.cpp": "3b9edd5cff3a85a0df41f1d30f5fe93cd4373ea5",
    "xbmc/threads/Lockables.h": "18509b14d8cc5393eb2288f018214a7125b8bf25",
    "xbmc/threads/CriticalSection.h": "5aaf8aa5892f110cce2415bb5525fd647beeecd9",
    "xbmc/platform/posix/threads/RecursiveMutex.h": "eed0fb2d6a36b4fa334c9c9f333e630d334e1058",
    "xbmc/platform/posix/threads/RecursiveMutex.cpp": "19a940e518bca78d3669c63460db21e95e63d647",
    "xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodecFFmpeg.cpp": "d66378fa078863b2f2f0735417f47aba05e744ea",
    "LICENSE.md": "a6538c0336ea5e4cbb2b106ee4433d3352dd9309",
    "LICENSES/README.md": "b4f008cc4baf548e0cc53d222dd15824b7148780",
    "LICENSES/GPL-2.0-or-later": "a814663c2b8f64d7706bff48bd6380530690649f"
}
def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
def exact_lines(data,start,end,first,last):
    # 1-based inclusive, preserve all original bytes/newlines.
    lines=data.splitlines(keepends=True)
    part=lines[start-1:end]
    assert part and part[0].strip()==first and part[-1].strip()==last
    return b"".join(part)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    src=args.source.resolve()
    out=args.out.resolve()
    head=subprocess.check_output(["git","-c","safe.directory="+str(src),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if head!=PIN:raise ValueError(f"Kodi source mismatch: {head}")
    data={}
    for path,sha in BLOBS.items():
        raw=(src/path).read_bytes()
        if git_blob(raw)!=sha:raise ValueError(f"Git blob mismatch {path}")
        data[path]=raw
    codec=data["xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodecFFmpeg.cpp"]
    base=data["xbmc/cores/VideoPlayer/Buffers/VideoBuffer.cpp"]
    # Preserve exact Kodi license notice and exact selected bodies.
    notice=b"".join(codec.splitlines(keepends=True)[:8])
    pool=exact_lines(codec,69,186,b"class CVideoBufferFFmpeg : public CVideoBuffer",b"}")
    methods=exact_lines(base,21,174,b"CVideoBuffer::CVideoBuffer(int id)",b"}")
    out.mkdir(parents=True,exist_ok=True)
    (out/"kodi_original_pool.inc").write_bytes(notice+
        b'\n#include "cores/VideoPlayer/Buffers/VideoBuffer.h"\n#include <mutex>\n#include <memory>\nextern "C" {\n#include <libavcodec/avcodec.h>\n}\n'+pool+b"\n")
    (out/"kodi_original_buffer.cpp").write_bytes(b"".join(base.splitlines(keepends=True)[:8])+
        b'\n#include "cores/VideoPlayer/Buffers/VideoBuffer.h"\n#include <string.h>\n#include <utility>\n'+methods+b"\n")
    # WUT/newlib provides recursive pthread mutexes, but not the
    # optional POSIX priority-protocol API. Match the stock Android guard
    # for the Wii U target only; leave every actual locking operation intact.
    mutex=data["xbmc/platform/posix/threads/RecursiveMutex.cpp"]
    guard=b"#if !defined(TARGET_ANDROID)\n"
    if mutex.count(guard)!=1:raise ValueError("recursive mutex guard mismatch")
    mutex=mutex.replace(guard,b"#if !defined(TARGET_ANDROID) && !defined(__WIIU__)\n",1)
    (out/"kodi_recursive_mutex.cpp").write_bytes(mutex)
    report="source="+PIN+"\n"
    report+="\n".join(f"blob {sha} {path}" for path,sha in BLOBS.items())+"\n"
    report+=f"exact DVDVideoCodecFFmpeg.cpp lines69-186 sha256={hashlib.sha256(pool).hexdigest()}\n"
    report+=f"exact VideoBuffer.cpp lines21-174 sha256={hashlib.sha256(methods).hexdigest()}\n"
    report+=f"Wii U platform guard only RecursiveMutex.cpp sha256={hashlib.sha256(mutex).hexdigest()} (no priority protocol claim)\n"
    (out/"source-proof.txt").write_text(report)
    print("KODI_WIIU_ORIGINAL_BUFFER_STAGE_PASS")
if __name__=="__main__":
    main()
