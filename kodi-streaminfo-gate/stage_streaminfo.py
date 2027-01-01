#!/usr/bin/env python3
"""Stage CDVDStreamInfo hint-to-hint originale, senza overload demux o sessione crypto."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
P="xbmc/cores/VideoPlayer/"
H=P+"DVDStreamInfo.h";C=P+"DVDStreamInfo.cpp";D=P+"DVDDemuxers/DVDDemux.h";I=P+"Interface/StreamInfo.h";R=P+"Interface/DemuxCrypto.h"
BLOBS={H:"1da58a7e6ae50a84d7782d73a70098af4c911725",C:"08c1c6805d6de78a9f7dd4d55fe8cf7ead10b087",
       D:"a1d229b5b6d89686ddc1d25b9fa06baf0116ff09",I:"df67662e9bb3ccc6da584398cf8916bd60c39d2a",R:"b5a7dffee48a734243399e73288182a3a9765727"}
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
    hdr=b'#pragma once\n#include "kodi_extradata_original.h"\n#include <memory>\n#include <string>\nextern "C" {\n#include <libavcodec/avcodec.h>\n#include <libavutil/dovi_meta.h>\n#include <libavutil/mastering_display_metadata.h>\n}\n'
    hdr+=exact(D,23,26,b'namespace ADDON',b'}')+exact(D,44,64,b'enum StreamType',b'};')
    hdr+=exact(I,18,39,b'enum StreamFlags',b'};')
    hdr+=exact(R,17,47,b'enum CryptoSessionSystem : uint8_t',b'};')
    hdr+=exact(H,19,127,b'#define CODEC_FORCE_SOFTWARE 0x01',b'};')
    body=b'#include "kodi_streaminfo_original.h"\n#include <cstring>\n'
    body+=exact(C,16,24,b'CDVDStreamInfo::CDVDStreamInfo() : extradata{}',b'}')
    body+=exact(C,31,179,b'CDVDStreamInfo::~CDVDStreamInfo() = default;',b'}')
    body+=exact(C,190,250,b'void CDVDStreamInfo::Assign(const CDVDStreamInfo& right, bool withextradata)',b'}')
    lines.append("stage header sha256="+hashlib.sha256(hdr).hexdigest())
    lines.append("stage body sha256="+hashlib.sha256(body).hexdigest())
    lines.append("complete exact CDVDStreamInfo class declaration; include closure selected; demux overloads not linked; crypto declarations genuine but null fixture only")
    (stage/"kodi_streaminfo_original.h").write_bytes(hdr)
    (stage/"kodi_streaminfo_original.cpp").write_bytes(body)
    (stage/"streaminfo-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_STREAMINFO_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
