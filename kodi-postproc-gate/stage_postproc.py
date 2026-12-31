#!/usr/bin/env python3
"""Stage CDVDVideoPPFFmpeg originale con Picture/manager e CPU autentici."""
import argparse
import hashlib
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
    "xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodec.h":"adb8b51242b12842c5371130fb8e0e51612f92ca",
    "xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodec.cpp":"d8554d33b6e2c45f9f87c22e3f82f8029bcf9a07",
    "xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoPPFFmpeg.h":"386a4c7d672c36a890a341939ea0e12abbe613cd",
    "xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoPPFFmpeg.cpp":"481d44672dbac840824a56e86d06afe5418e84b7",
    "xbmc/cores/VideoPlayer/Process/ProcessInfo.h":"adac47b53db10539a6b2bfb17ac67ee9013714af",
    "xbmc/cores/VideoPlayer/Process/ProcessInfo.cpp":"02e882ef383b0826858037ddff0ecebb1f63bef9",
    "xbmc/cores/VideoPlayer/Interface/StreamInfo.h":"df67662e9bb3ccc6da584398cf8916bd60c39d2a",
    "xbmc/cores/VideoPlayer/Interface/TimingConstants.h":"3f526cc7e893014cea18cf21dca70986811e7e3b",
    "xbmc/cores/FFmpeg.h":"39466b9527f5930863d85ab43e059c3181720819",
}
PRIOR={
    "kodi-buffer-manager-gate/stage_manager.py":"a3ea97aeb8821b1e261adddb26725d3102c28ea7",
    "kodi-cpu-service-gate/stage_cpu.py":"ddffb5166b5fa227544d1cbf1010badcc0fdf924",
    "kodi-cpu-service-gate/source/wiiu_cpu_info.cpp":"5bf4a0859188e8bacac88c6a4a10a0b0a24cdc1b",
    "ffmpeg-postproc-gate/build.sh":"cfa20fbe5378ff8270820c25548984e42dae8fac",
    "ffmpeg-postproc-gate/source/main.c":"51e422d04d9bd594fa4a617d8bffba5194d16dba",
    "ffmpeg-postproc-gate/tests/host_reference.py":"5c687670e495e64d74600cbb6f0055656fd71293",
}
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
def stage(data):
    report=[]
    def exact(path,a,b,first,last):
        v=data[path].splitlines(keepends=True)[a-1:b]
        if len(v)!=b-a+1 or v[0].strip()!=first or v[-1].strip()!=last:
            raise ValueError(f"Range Kodi non corrispondente {path}:{a}-{b}")
        raw=b"".join(v)
        report.append(f"exact {path}:{a}-{b} sha256={hashlib.sha256(raw).hexdigest()}")
        return raw
    p="xbmc/cores/VideoPlayer/"
    vh=p+"DVDCodecs/Video/DVDVideoCodec.h";vc=p+"DVDCodecs/Video/DVDVideoCodec.cpp"
    ph=p+"Process/ProcessInfo.h";pc=p+"Process/ProcessInfo.cpp"
    pp_h=p+"DVDCodecs/Video/DVDVideoPPFFmpeg.h";pp_c=p+"DVDCodecs/Video/DVDVideoPPFFmpeg.cpp"
    note=b"".join(data[pp_h].splitlines(keepends=True)[:8])
    hdr=note+b'''
#pragma once
#include "cores/VideoPlayer/Buffers/VideoBuffer.h"
#include "cores/VideoPlayer/Interface/TimingConstants.h"
#include <string>
extern "C" {
#include <libavutil/mastering_display_metadata.h>
}
'''+exact(p+"Interface/StreamInfo.h",33,39,b"enum class StreamHdrType",b"};")+b"\n"
    hdr+=exact(vh,27,107,b"// when modifying these structures, make sure you update all codecs accordingly",b"#define DVP_QSCALE_H264             3")+b"\n"
    # Dichiarazione limitata del solo gestore originale, non ABI completa ProcessInfo.
    hdr+=b"class CProcessInfo\n{\npublic:\n"+exact(ph,59,59,b"CVideoBufferManager& GetVideoBufferManager();",b"CVideoBufferManager& GetVideoBufferManager();")+b"private:\n"+exact(ph,141,141,b"CVideoBufferManager m_videoBufferManager;",b"CVideoBufferManager m_videoBufferManager;")+b"};\n"
    hdr+=exact(pp_h,17,40,b"class CDVDVideoPPFFmpeg",b"};")+b"\n"
    body=note+b'''
#include "kodi_postproc_original.h"
#include "kodi_clog_original.h"
#include "utils/CPUInfo.h"
#include "ServiceBroker.h"
extern "C" {
#include <libpostproc/postprocess.h>
#include <libavutil/mem.h>
}
'''+exact("xbmc/cores/FFmpeg.h",45,60,b"inline int PPCPUFlags()",b"}")+b"\n"
    body+=exact(vc,20,111,b"VideoPicture::VideoPicture() = default;",b"VideoPicture& VideoPicture::operator=(VideoPicture const&) = default;")+b"\n"
    body+=exact(pc,299,302,b"CVideoBufferManager& CProcessInfo::GetVideoBufferManager()",b"}")+b"\n"
    body+=exact(pp_c,18,131,b"CDVDVideoPPFFmpeg::CDVDVideoPPFFmpeg(CProcessInfo &processInfo):",b"}")+b"\n"
    return hdr,body,report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path);parser.add_argument("stage",type=Path)
    args=parser.parse_args();src=args.source.resolve();out=args.stage.resolve()
    rev=subprocess.check_output(["git","-c","safe.directory="+str(src),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=PIN:raise ValueError("Kodi source non corrispondente")
    data={}
    for path,sha in BLOBS.items():
        raw=(src/path).read_bytes()
        if blob(raw)!=sha:raise ValueError("Blob non corrispondente "+path)
        data[path]=raw
    for path,sha in PRIOR.items():
        if blob((ROOT/path).read_bytes())!=sha:raise ValueError("Blob precedente non corrispondente "+path)
    hdr,body,report=stage(data)
    (out/"kodi_postproc_original.h").write_bytes(hdr)
    (out/"kodi_postproc_original.cpp").write_bytes(body)
    lines=["source="+PIN]+[f"blob {h} {k}" for k,h in BLOBS.items()]+[f"prior {h} {k}" for k,h in PRIOR.items()]+report
    lines += ["stage header sha256="+hashlib.sha256(hdr).hexdigest(),
              "stage methods sha256="+hashlib.sha256(body).hexdigest(),
              "Original CDVDVideoPPFFmpeg methods, VideoPicture, PPCPUFlags and actual CProcessInfo manager accessor; bounded ProcessInfo ABI only, no SettingsComponent."]
    (out/"original-postproc-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_KODI_POSTPROC_SOURCE_STAGE_PASS")
if __name__=="__main__":
    main()
