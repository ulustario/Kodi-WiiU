#!/usr/bin/env python3
"""Stage FilterOpen/FilterProcess Kodi effettivi con deint cache originale."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import subprocess
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("adddata_stage",ROOT/"kodi-adddata-gate/stage_adddata.py")
add=importlib.util.module_from_spec(spec)
spec.loader.exec_module(add)
previous=add.previous
base=add.base
PIN=base.PIN
PRIOR={
    "kodi-adddata-gate/stage_adddata.py":"8e366792b77e24ec070a3c385c3a79647c48373f",
    "ffmpeg-filter-gate/source/main.c":"a97b5f7e6471df1cd845c78690beb226b0d9d647",
    "kodi-clog-gate/stage_clog.py":"ee0c376defd8b6b61d65d48b0405b5a6ca82cb27",
    "kodi-clog-gate/source/wiiu_platform_log_chunked.cpp":"66f52afd5ace6dfddd78206309e19d83af2d82e8",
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
    p="xbmc/cores/VideoPlayer/"
    h=p+"DVDCodecs/Video/DVDVideoCodecFFmpeg.h"
    c=p+"DVDCodecs/Video/DVDVideoCodecFFmpeg.cpp"
    dh="xbmc/cores/DataCacheCore.h";dc="xbmc/cores/DataCacheCore.cpp"
    ph=p+"Process/ProcessInfo.h";pc=p+"Process/ProcessInfo.cpp"
    needle=b"class CDataCacheCore\n{\npublic:\n"
    if prior_header.count(needle)!=1:raise ValueError("Cache precedente non corrispondente")
    hdr=prior_header.replace(needle,needle+exact(dh,35,36,b"void SetVideoDeintMethod(std::string method);",b"std::string GetVideoDeintMethod();"))
    needle=b"class CProcessInfo\n{\npublic:\n"
    if hdr.count(needle)!=1:raise ValueError("ProcessInfo precedente non corrispondente")
    hdr=hdr.replace(needle,needle+exact(ph,39,40,b"void SetVideoDeintMethod(const std::string &method);",b"std::string GetVideoDeintMethod();"))
    needle=b"  float m_videoDAR;\n"
    if hdr.count(needle)!=1:raise ValueError("Campo ProcessInfo precedente non corrispondente")
    hdr=hdr.replace(needle,exact(ph,130,130,b"std::string m_videoDeintMethod;",b"std::string m_videoDeintMethod;")+needle)
    if not hdr.endswith(b"};\n"):raise ValueError("Classe codec gate non corrispondente")
    hdr=hdr.replace(b"#include <string>\n",b"#include <string>\n#include <vector>\n",1)
    fields=exact(h,72,73,b"AVFrame* m_pFilterFrame = nullptr;;",b"bool m_filterEof = false;")
    fields+=exact(h,91,91,b"std::vector<AVPixelFormat> m_formats;",b"std::vector<AVPixelFormat> m_formats;")
    hdr=hdr[:-3]+b"""  int FilterOpen(const std::string& filters, bool scale);
  CDVDVideoCodec::VCReturn FilterProcess(AVFrame* frame);
"""+fields+b"};\n"
    body=prior_body+b'''
#include "ServiceBroker.h"
#include "utils/StringUtils.h"
extern "C" {
#include <libavfilter/buffersrc.h>
#include <libavfilter/buffersink.h>
#include <libavutil/opt.h>
}
'''+exact(dc,105,117,b"void CDataCacheCore::SetVideoDeintMethod(std::string method)",b"}")+b"\n"
    body+=exact(pc,121,136,b"void CProcessInfo::SetVideoDeintMethod(const std::string &method)",b"}")+b"\n"
    body+=exact(c,1165,1278,b"int CDVDVideoCodecFFmpeg::FilterOpen(const std::string& filters, bool scale)",b"}")+b"\n"
    body+=exact(c,1293,1328,b"CDVDVideoCodec::VCReturn CDVDVideoCodecFFmpeg::FilterProcess(AVFrame* frame)",b"}")+b"\n"
    return hdr,body,report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path);parser.add_argument("stage",type=Path)
    args=parser.parse_args();src=args.source.resolve();out=args.stage.resolve()
    rev=subprocess.check_output(["git","-c","safe.directory="+str(src),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=PIN:raise ValueError("Kodi source non corrispondente")
    blobs=dict(base.BLOBS);blobs[previous.DVD_RESOURCE]=previous.RESOURCE_SHA;blobs.update(add.NEW_BLOBS)
    upstream=base.verified(src,blobs)
    base.verified(ROOT,PRIOR)
    hdr,body,_=base.stage(upstream)
    hdr,body,_=previous.stage(upstream,hdr,body)
    hdr,body,_=add.stage(upstream,hdr,body)
    header=out/"kodi_picture_original.h";methods=out/"kodi_picture_original.cpp"
    if header.read_bytes()!=hdr or methods.read_bytes()!=body:raise ValueError("Stage AddData precedente non identico")
    new_header,new_body,report=stage(upstream,hdr,body)
    header.write_bytes(new_header);methods.write_bytes(new_body)
    lines=["source="+PIN]+[f"prior {sha} {p}" for p,sha in PRIOR.items()]+report
    lines += ["stage header sha256="+hashlib.sha256(new_header).hexdigest(),
              "stage methods sha256="+hashlib.sha256(new_body).hexdigest(),
              "Original FilterOpen/FilterProcess, real CProcessInfo/DataCacheCore deint methods; bounded ABI, no GetPicture/SetPictureParams/settings."]
    (out/"filter-core-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_FILTER_CORE_SOURCE_STAGE_PASS")
if __name__=="__main__":
    main()
