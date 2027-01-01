#!/usr/bin/env python3
"""Stage completo della classe originale FFmpegExtraData, metodi ownership."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={"xbmc/cores/FFmpeg.h":"39466b9527f5930863d85ab43e059c3181720819",
       "xbmc/cores/FFmpeg.cpp":"1bf2c331cade58668270e66fc57ed466f6b51bc3"}
def main():
    source=Path(sys.argv[1]).resolve(); stage=Path(sys.argv[2]).resolve()
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    lines=["source="+PIN];data={}
    for path,sha in BLOBS.items():
        b=(source/path).read_bytes();assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha,path
        data[path]=b;lines.append("blob "+sha+" "+path)
    def exact(p,a,b,first,last):
        v=data[p].splitlines(keepends=True)[a-1:b]
        assert len(v)==b-a+1 and v[0].strip()==first and v[-1].strip()==last
        raw=b"".join(v);lines.append(f"exact {p}:{a}-{b} sha256="+hashlib.sha256(raw).hexdigest());return raw
    hdr=b"#pragma once\n#include <cstddef>\n#include <cstdint>\n"+exact("xbmc/cores/FFmpeg.h",75,109,b"class FFmpegExtraData",b"};")
    body=b'#include "kodi_extradata_original.h"\nextern "C" {\n#include <libavcodec/defs.h>\n#include <libavutil/mem.h>\n}\n#include <cstring>\n#include <new>\n#include <utility>\n'
    body+=exact("xbmc/cores/FFmpeg.cpp",138,214,b"FFmpegExtraData::FFmpegExtraData(size_t size)",b"}")
    lines.append("stage header sha256="+hashlib.sha256(hdr).hexdigest())
    lines.append("stage body sha256="+hashlib.sha256(body).hexdigest())
    (stage/"kodi_extradata_original.h").write_bytes(hdr)
    (stage/"kodi_extradata_original.cpp").write_bytes(body)
    (stage/"extradata-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_EXTRADATA_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
