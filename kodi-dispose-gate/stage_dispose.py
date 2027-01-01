#!/usr/bin/env python3
"""Stage Dispose/FilterClose originali, solo diagnostica ownership software."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
P="xbmc/cores/VideoPlayer/"
H=P+"DVDCodecs/Video/DVDVideoCodecFFmpeg.h"
C=P+"DVDCodecs/Video/DVDVideoCodecFFmpeg.cpp"
B=P+"DVDCodecs/Video/DVDVideoCodec.h"
R=P+"DVDResource.h"
BLOBS={H:"86c83cd1a0ee21c697ec814297e61c995227a584",C:"d66378fa078863b2f2f0735417f47aba05e744ea",
       B:"adb8b51242b12842c5371130fb8e0e51612f92ca",R:"56a1e758cfebaf80d152e47522e2aabf2f81dab1"}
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
    hdr=b'#pragma once\n#include "cores/VideoPlayer/DVDResource.h"\nextern "C" {\n#include <libavcodec/avcodec.h>\n#include <libavfilter/avfilter.h>\n}\n#include <string>\nstruct VideoPicture;\nclass CDVDVideoCodec { public:\n'
    hdr+=exact(B,117,128,b'enum VCReturn',b'};')+b"};\n"
    hdr+=exact(B,251,265,b'class IHardwareDecoder : public IDVDResourceCounted<IHardwareDecoder>',b'};')
    hdr+=b"// Gate locale: solo campi dei due metodi; nessun ABI codec completo.\nclass CDVDVideoCodecFFmpeg { public:\n"
    hdr+=exact(H,49,49,b'void Dispose();',b'void Dispose();')
    hdr+=exact(H,53,53,b'void FilterClose();',b'void FilterClose();')
    hdr+=exact(H,62,64,b'AVFrame* m_pFrame = nullptr;;',b'AVCodecContext* m_pCodecContext = nullptr;;')
    hdr+=exact(H,69,72,b'AVFilterGraph* m_pFilterGraph = nullptr;',b'AVFrame* m_pFilterFrame = nullptr;;')
    hdr+=exact(H,86,86,b'IHardwareDecoder *m_pHardware = nullptr;',b'IHardwareDecoder *m_pHardware = nullptr;')+b"};\n"
    body=b'#include "kodi_dispose_original.h"\n#include "kodi_clog_original.h"\n'
    body+=exact(C,469,483,b'void CDVDVideoCodecFFmpeg::Dispose()',b'}')
    body+=exact(C,1280,1291,b'void CDVDVideoCodecFFmpeg::FilterClose()',b'}')
    lines.append("stage header sha256="+hashlib.sha256(hdr).hexdigest())
    lines.append("stage body sha256="+hashlib.sha256(body).hexdigest())
    lines.append("bounded fields only, original IHardwareDecoder declaration and IDVDResourceCounted full header; never instantiate fake hardware")
    (stage/"kodi_dispose_original.h").write_bytes(hdr)
    (stage/"kodi_dispose_original.cpp").write_bytes(body)
    (stage/"dispose-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_DISPOSE_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
