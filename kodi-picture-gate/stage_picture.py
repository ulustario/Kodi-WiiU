#!/usr/bin/env python3
"""Stage esatto dei metodi VideoPicture / GetPictureCommon / DAR.
Gate delimitato: dichiarazioni locali dei soli stati letti, non ABI completa."""
import argparse
import hashlib
from pathlib import Path
import subprocess

PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
    "xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodec.h":"adb8b51242b12842c5371130fb8e0e51612f92ca",
    "xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodec.cpp":"d8554d33b6e2c45f9f87c22e3f82f8029bcf9a07",
    "xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodecFFmpeg.h":"86c83cd1a0ee21c697ec814297e61c995227a584",
    "xbmc/cores/VideoPlayer/DVDCodecs/Video/DVDVideoCodecFFmpeg.cpp":"d66378fa078863b2f2f0735417f47aba05e744ea",
    "xbmc/cores/VideoPlayer/DVDStreamInfo.h":"1da58a7e6ae50a84d7782d73a70098af4c911725",
    "xbmc/cores/VideoPlayer/Process/ProcessInfo.h":"adac47b53db10539a6b2bfb17ac67ee9013714af",
    "xbmc/cores/VideoPlayer/Process/ProcessInfo.cpp":"02e882ef383b0826858037ddff0ecebb1f63bef9",
    "xbmc/cores/DataCacheCore.h":"4fdf96668dd368bbdd7b5de05a4bf1204222910b",
    "xbmc/cores/DataCacheCore.cpp":"2a308b471dfd4d139dcf57b9a275b185eff8fef1",
    "xbmc/cores/VideoPlayer/Interface/StreamInfo.h":"df67662e9bb3ccc6da584398cf8916bd60c39d2a",
    "xbmc/cores/VideoPlayer/Interface/TimingConstants.h":"3f526cc7e893014cea18cf21dca70986811e7e3b",
}
PREVIOUS={
    "kodi-buffer-gate/source/main.cpp":"02ea2602dcb7f3c83e84f8915ff9c300e673e6fc",
    "kodi-buffer-gate/source/decode_bridge.c":"b82da712703804b357541885c5cdda095f8d8328",
    "kodi-buffer-gate/source/decode_bridge.h":"d372c6fde94e95f286c8dd0c7a878e99d741514d",
    "kodi-buffer-gate/stage_original.py":"f7b2af869c78c5c89ba81971e5984c01bfd46b68",
    "ffcodec-mp4-gate/source/main.c":"e006c10d4270bd9a2e69e81597cb3770c7a7ce8b",
    "ffmpeg-gate/source/fixture_h264.h":"c9a25143b1955c481b070100f4cc01d519f94a41",
    "ffcodec-mp4-gate/source/fixture_mp4.h":"5ff04ce1c8c1fbb013fa9435de577fc2758a4089",
}

def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()

def verified(root,blobs):
    d={}
    for path,sha in blobs.items():
        raw=(root/path).read_bytes()
        if git_blob(raw)!=sha:raise ValueError("Blob non corrispondente "+path)
        d[path]=raw
    return d

def stage(data):
    report=[]
    def get(path,a,b,first,last):
        lines=data[path].splitlines(keepends=True)
        part=lines[a-1:b]
        if len(part)!=b-a+1 or part[0].strip()!=first or part[-1].strip()!=last:
            raise ValueError(f"Range Kodi non corrispondente {path}:{a}-{b}")
        raw=b"".join(part)
        report.append(f"exact {path}:{a}-{b} sha256={hashlib.sha256(raw).hexdigest()}")
        return raw
    root="xbmc/cores/VideoPlayer/"
    h=root+"DVDCodecs/Video/DVDVideoCodec.h"
    c=root+"DVDCodecs/Video/DVDVideoCodec.cpp"
    ffh=root+"DVDCodecs/Video/DVDVideoCodecFFmpeg.h"
    ffc=root+"DVDCodecs/Video/DVDVideoCodecFFmpeg.cpp"
    hints=root+"DVDStreamInfo.h"
    ph=root+"Process/ProcessInfo.h"
    pc=root+"Process/ProcessInfo.cpp"
    dh="xbmc/cores/DataCacheCore.h"
    dc="xbmc/cores/DataCacheCore.cpp"
    stream=root+"Interface/StreamInfo.h"
    notice=b"".join(data[h].splitlines(keepends=True)[:8])
    hdr=notice+b'''
#pragma once
#include "cores/VideoPlayer/Buffers/VideoBuffer.h"
#include "cores/VideoPlayer/Interface/TimingConstants.h"
#include <cstdint>
#include <cmath>
#include <memory>
#include <string>
#include <mutex>
extern "C" {
#include <libavcodec/avcodec.h>
#include <libavutil/mastering_display_metadata.h>
}
'''+get(stream,33,39,b"enum class StreamHdrType",b"};")+b"\n"+get(h,27,107,b"// when modifying these structures, make sure you update all codecs accordingly",b"#define DVP_QSCALE_H264             3")+b'''
// Dichiarazioni gate-locali: conservano esattamente i campi e le firme
// dei metodi eseguiti. Non sono l'ABI completa di DataCache/ProcessInfo,
// CDVDStreamInfo o CDVDVideoCodecFFmpeg; nessun ServiceBroker o vtable finto.
class CDataCacheCore
{
public:
'''+get(dh,46,47,b"void SetVideoDAR(float dar);",b"float GetVideoDAR();")+b"private:\n"+get(dh,201,214,b"CCriticalSection m_videoPlayerSection;",b"} m_playerVideoInfo;")+b'''
};
class CProcessInfo
{
public:
  explicit CProcessInfo(CDataCacheCore* cache) : m_dataCache(cache), m_videoDAR(0.0f) {}
'''+get(ph,49,50,b"void SetVideoDAR(float dar);",b"float GetVideoDAR();")+b"private:\n"+get(ph,125,125,b"CDataCacheCore *m_dataCache = nullptr;",b"CDataCacheCore *m_dataCache = nullptr;")+get(ph,136,136,b"float m_videoDAR;",b"float m_videoDAR;")+get(ph,140,140,b"mutable CCriticalSection m_videoCodecSection;",b"mutable CCriticalSection m_videoCodecSection;")+b'''
};
class CDVDStreamInfo
{
public:
'''+get(hints,74,80,b"StreamHdrType hdrType;",b"std::shared_ptr<AVContentLightMetadata> contentLightMetadata;")+b'''
};
class CDVDVideoCodecFFmpeg
{
public:
  explicit CDVDVideoCodecFFmpeg(CProcessInfo& info) : m_processInfo(info), m_hints{} {}
  bool GetPictureCommon(VideoPicture* pVideoPicture);
'''+get(h,247,247,b"CProcessInfo &m_processInfo;",b"CProcessInfo &m_processInfo;")+get(ffh,62,62,b"AVFrame* m_pFrame = nullptr;;",b"AVFrame* m_pFrame = nullptr;;")+get(ffh,64,64,b"AVCodecContext* m_pCodecContext = nullptr;;",b"AVCodecContext* m_pCodecContext = nullptr;;")+get(ffh,88,88,b"double m_dts = DVD_NOPTS_VALUE;",b"double m_dts = DVD_NOPTS_VALUE;")+get(ffh,92,93,b"double m_decoderPts = DVD_NOPTS_VALUE;",b"int m_skippedDeint = 0;")+get(ffh,95,96,b"bool m_requestSkipDeint = false;",b"int m_codecControlFlags = 0;")+get(ffh,98,99,b"double m_DAR = 1.0;",b"CDVDStreamInfo m_hints;")+b"};\n"
    body=notice+b'''
#include "kodi_picture_original.h"
extern "C" {
#include <libavutil/video_enc_params.h>
#include <libavutil/mem.h>
#include <libavutil/dict.h>
}
'''+get(ffc,40,45,b"#ifndef TARGET_POSIX",b"#endif")+b"\n"+get(c,20,111,b"VideoPicture::VideoPicture() = default;",b"VideoPicture& VideoPicture::operator=(VideoPicture const&) = default;")+b"\n"+get(dc,183,195,b"void CDataCacheCore::SetVideoDAR(float dar)",b"}")+b"\n"+get(pc,208,223,b"void CProcessInfo::SetVideoDAR(float dar)",b"}")+b"\n"+get(ffc,958,1163,b"bool CDVDVideoCodecFFmpeg::GetPictureCommon(VideoPicture* pVideoPicture)",b"}")+b"\n"
    return hdr,body,report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    src=args.source.resolve()
    out=args.out.resolve()
    repo=Path(__file__).resolve().parents[1]
    head=subprocess.check_output(["git","-c","safe.directory="+str(src),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if head!=PIN:raise ValueError("Kodi source non corrispondente")
    data=verified(src,BLOBS)
    verified(repo,PREVIOUS)
    hdr,body,report=stage(data)
    out.mkdir(parents=True,exist_ok=True)
    (out/"kodi_picture_original.h").write_bytes(hdr)
    (out/"kodi_picture_original.cpp").write_bytes(body)
    lines=["source="+PIN]+[f"blob {sha} {p}" for p,sha in BLOBS.items()]
    lines += [f"prior-stock-buffer {sha} {p}" for p,sha in PREVIOUS.items()]+report
    lines += [f"stage header sha256={hashlib.sha256(hdr).hexdigest()}",
              f"stage methods sha256={hashlib.sha256(body).hexdigest()}",
              "Bounded gate declarations only; no full codec ABI/ServiceBroker."]
    (out/"picture-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_PICTURE_SOURCE_STAGE_PASS")

if __name__=="__main__":
    main()
