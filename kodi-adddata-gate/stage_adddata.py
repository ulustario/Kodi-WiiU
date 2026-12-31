#!/usr/bin/env python3
"""Stage AddData/Reset/FilterClose/CDropControl originali, niente GetPicture finto."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import subprocess
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("state_stage",ROOT/"kodi-codec-state-gate/stage_state.py")
previous=importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
base=previous.base
PIN=base.PIN
DEMUX="xbmc/cores/VideoPlayer/Interface/DemuxPacket.h"
C_API="xbmc/addons/kodi-dev-kit/include/kodi/c-api/addon-instance/inputstream/"
NEW_BLOBS={
    DEMUX:"a8ffb9807b3e5a67831dba3c87209b4e9657df57",
    C_API+"demux_packet.h":"79686abc9b7b2380c1950eceefc50673faee4fc1",
    C_API+"timing_constants.h":"a226a0dbcb053a1ffdc457a2d4888dd23ec8a392",
}
PRIOR={
    "kodi-codec-state-gate/stage_state.py":"552e648f38d8188b20005e9b38b5801e825d16aa",
    "kodi-clog-gate/stage_clog.py":"ee0c376defd8b6b61d65d48b0405b5a6ca82cb27",
    "kodi-clog-gate/source/wiiu_platform_log_chunked.cpp":"66f52afd5ace6dfddd78206309e19d83af2d82e8",
    "kodi-buffer-gate/source/main.cpp":"02ea2602dcb7f3c83e84f8915ff9c300e673e6fc",
    "kodi-buffer-gate/source/decode_bridge.c":"b82da712703804b357541885c5cdda095f8d8328",
    "ffmpeg-filter-gate/build.sh":"d5838fb75ed817e2d74b232ce6d03edc37c912c8",
    "kodi-platform-log-gate/build.sh":"3b3bcb3ca5beb114d1e0791d7a7f61c89577c7df",
    "kodi-platform-log-gate/patch_spdlog.py":"f1c06de34257f82a59104dc09903ca5c21bb0d9f",
}
def stage(data, prior_header, prior_body):
    report=[]
    def exact(path,a,b,first,last):
        v=data[path].splitlines(keepends=True)[a-1:b]
        if len(v)!=b-a+1 or v[0].strip()!=first or v[-1].strip()!=last:
            raise ValueError(f"Range Kodi non corrispondente {path}:{a}-{b}")
        raw=b"".join(v)
        report.append(f"exact {path}:{a}-{b} sha256={hashlib.sha256(raw).hexdigest()}")
        return raw
    p="xbmc/cores/VideoPlayer/DVDCodecs/Video/"
    h=p+"DVDVideoCodecFFmpeg.h";c=p+"DVDVideoCodecFFmpeg.cpp"
    needle=b"class CDVDVideoCodecFFmpeg\n"
    if prior_header.count(needle)!=1 or not prior_header.endswith(b"};\n"):
        raise ValueError("Dichiarazione precedente non corrispondente")
    hdr=prior_header.replace(needle,b'''#include "cores/VideoPlayer/Interface/DemuxPacket.h"
extern "C" {
#include <libavfilter/avfilter.h>
}
// Estensione del gate; la base contiene solo l'enum VCReturn originale.
// Non e' la gerarchia codec, settings o GetPicture completa.
class CDVDVideoCodecFFmpeg : public CDVDVideoCodec
''')
    fields=exact(h,67,67,b"std::string m_filters;",b"std::string m_filters;")
    fields+=exact(h,69,71,b"AVFilterGraph* m_pFilterGraph = nullptr;",b"AVFilterContext* m_pFilterOut = nullptr;;")
    fields+=exact(h,74,74,b"bool m_eof = false;",b"bool m_eof = false;")
    fields+=exact(h,89,90,b"bool m_started = false;",b"bool m_startedInput = false;")
    fields+=exact(h,97,97,b"bool m_interlaced = false;",b"bool m_interlaced = false;")
    fields+=exact(h,102,116,b"struct CDropControl",b"} m_dropCtrl;")
    hdr=hdr[:-3]+b"""  bool AddData(const DemuxPacket& packet);
  void Reset();
  void FilterClose();
"""+fields+b"};\n"
    body=prior_body+b'''
#include "kodi_clog_original.h"
#include <cerrno>
#include <cstring>
#include <cstdlib>
#include <cmath>
'''+exact(c,192,245,b"CDVDVideoCodecFFmpeg::CDropControl::CDropControl()",b"}")+b"\n"
    body+=exact(c,571,647,b"bool CDVDVideoCodecFFmpeg::AddData(const DemuxPacket &packet)",b"}")+b"\n"
    body+=exact(c,928,947,b"void CDVDVideoCodecFFmpeg::Reset()",b"}")+b"\n"
    body+=exact(c,1280,1291,b"void CDVDVideoCodecFFmpeg::FilterClose()",b"}")+b"\n"
    return hdr,body,report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("stage",type=Path)
    args=parser.parse_args()
    src=args.source.resolve()
    out=args.stage.resolve()
    rev=subprocess.check_output(["git","-c","safe.directory="+str(src),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=PIN:raise ValueError("Kodi source non corrispondente")
    blobs=dict(base.BLOBS)
    blobs[previous.DVD_RESOURCE]=previous.RESOURCE_SHA
    blobs.update(NEW_BLOBS)
    upstream=base.verified(src,blobs)
    base.verified(ROOT,PRIOR)
    hdr,body,_=base.stage(upstream)
    hdr,body,_=previous.stage(upstream,hdr,body)
    header=out/"kodi_picture_original.h"
    methods=out/"kodi_picture_original.cpp"
    if header.read_bytes()!=hdr or methods.read_bytes()!=body:raise ValueError("Stage precedente non identico")
    new_header,new_body,report=stage(upstream,hdr,body)
    header.write_bytes(new_header);methods.write_bytes(new_body)
    lines=["source="+PIN]+[f"blob {sha} {p}" for p,sha in NEW_BLOBS.items()]
    lines += [f"prior {sha} {p}" for p,sha in PRIOR.items()]+report
    lines += ["stage header sha256="+hashlib.sha256(new_header).hexdigest(),
              "stage methods sha256="+hashlib.sha256(new_body).hexdigest(),
              "Original DemuxPacket, AddData/Reset/FilterClose/CDropControl bodies, real libavfilter and CLog core; bounded ABI, no full GetPicture/settings."]
    (out/"adddata-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_ADDDATA_SOURCE_STAGE_PASS")
if __name__=="__main__":
    main()
