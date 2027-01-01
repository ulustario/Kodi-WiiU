#!/usr/bin/env python3
"""Stage metodi metadata originali, solo decoder software reale."""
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
PH=P+"Process/ProcessInfo.h"
PC=P+"Process/ProcessInfo.cpp"
DH="xbmc/cores/DataCacheCore.h"
DC="xbmc/cores/DataCacheCore.cpp"
BLOBS={H:"86c83cd1a0ee21c697ec814297e61c995227a584",C:"d66378fa078863b2f2f0735417f47aba05e744ea",
       B:"adb8b51242b12842c5371130fb8e0e51612f92ca",R:"56a1e758cfebaf80d152e47522e2aabf2f81dab1",PH:"adac47b53db10539a6b2bfb17ac67ee9013714af",PC:"02e882ef383b0826858037ddff0ecebb1f63bef9",DH:"4fdf96668dd368bbdd7b5de05a4bf1204222910b",DC:"2a308b471dfd4d139dcf57b9a275b185eff8fef1"}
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
    hdr=b'#pragma once\n#include "cores/VideoPlayer/DVDResource.h"\n#include "threads/CriticalSection.h"\n#include <mutex>\n#include <string>\nextern "C" {\n#include <libavcodec/avcodec.h>\n}\nstruct VideoPicture;\nclass CDVDVideoCodec { public:\n'
    hdr+=exact(B,117,128,b'enum VCReturn',b'};')+b"};\n"
    hdr+=exact(B,251,265,b'class IHardwareDecoder : public IDVDResourceCounted<IHardwareDecoder>',b'};')
    hdr+=b"// Dichiarazioni gate-locali delimitate, non ABI completa.\nclass CDataCacheCore { public:\n CDataCacheCore() : m_playerVideoInfo{} {}\n"
    for a,b,first,last in [(32,34,b'void SetVideoDecoderName(std::string name, bool isHw);',b'bool IsVideoHwDecoder();'),(37,38,b'void SetVideoPixelFormat(std::string pixFormat);',b'std::string GetVideoPixelFormat();'),(41,43,b'void SetVideoDimensions(int width, int height);',b'int GetVideoHeight();')]:
        hdr+=exact(DH,a,b,first,last)
    hdr+=b"private:\n"+exact(DH,201,214,b'CCriticalSection m_videoPlayerSection;',b'} m_playerVideoInfo;')+b"};\n"
    hdr+=b"class CProcessInfo { public:\n explicit CProcessInfo(CDataCacheCore* cache):m_dataCache(cache),m_videoIsHWDecoder(false),m_videoWidth(0),m_videoHeight(0){}\n"
    for a,b,first,last in [(36,38,b'void SetVideoDecoderName(const std::string &name, bool isHw);',b'bool IsVideoHwDecoder();'),(41,42,b'void SetVideoPixelFormat(const std::string &pixFormat);',b'std::string GetVideoPixelFormat();'),(45,46,b'void SetVideoDimensions(int width, int height);',b'void GetVideoDimensions(int &width, int &height);')]:
        hdr+=exact(PH,a,b,first,last)
    hdr+=b"private:\n"+exact(PH,125,125,b'CDataCacheCore *m_dataCache = nullptr;',b'CDataCacheCore *m_dataCache = nullptr;')+exact(PH,128,129,b'bool m_videoIsHWDecoder;',b'std::string m_videoDecoderName;')+exact(PH,131,131,b'std::string m_videoPixelFormat;',b'std::string m_videoPixelFormat;')+exact(PH,133,134,b'int m_videoWidth;',b'int m_videoHeight;')+exact(PH,140,140,b'mutable CCriticalSection m_videoCodecSection;',b'mutable CCriticalSection m_videoCodecSection;')+b"};\n"
    hdr+=b"class CDVDVideoCodecFFmpeg { public:\n explicit CDVDVideoCodecFFmpeg(CProcessInfo& info):m_processInfo(info){}\n"
    getter=exact(H,39,39,b'const char* GetName() override { return m_name.c_str(); }; // m_name is never changed after open',b'const char* GetName() override { return m_name.c_str(); }; // m_name is never changed after open')
    hdr+=getter.replace(b' override',b'',1)
    hdr+=exact(H,45,45,b'IHardwareDecoder* GetHWAccel() override;',b'IHardwareDecoder* GetHWAccel() override;').replace(b' override',b'',1)
    hdr+=exact(H,56,56,b'void UpdateName();',b'void UpdateName();')
    hdr+=exact(B,247,247,b'CProcessInfo &m_processInfo;',b'CProcessInfo &m_processInfo;')
    hdr+=exact(H,64,64,b'AVCodecContext* m_pCodecContext = nullptr;;',b'AVCodecContext* m_pCodecContext = nullptr;;')
    hdr+=exact(H,84,84,b'std::string m_name;',b'std::string m_name;')
    hdr+=exact(H,86,86,b'IHardwareDecoder *m_pHardware = nullptr;',b'IHardwareDecoder *m_pHardware = nullptr;')+b"};\n"
    body=b'#include "kodi_metadata_original.h"\n#include "kodi_clog_original.h"\n'
    for p,a,b,first in [(C,541,554,b'void CDVDVideoCodecFFmpeg::UpdateName()'),(C,1406,1409,b'IHardwareDecoder* CDVDVideoCodecFFmpeg::GetHWAccel()'),(PC,96,119,b'void CProcessInfo::SetVideoDecoderName(const std::string &name, bool isHw)'),(PC,138,153,b'void CProcessInfo::SetVideoPixelFormat(const std::string &pixFormat)'),(PC,172,189,b'void CProcessInfo::SetVideoDimensions(int width, int height)'),(DC,82,102,b'void CDataCacheCore::SetVideoDecoderName(std::string name, bool isHw)'),(DC,119,131,b'void CDataCacheCore::SetVideoPixelFormat(std::string pixFormat)'),(DC,147,167,b'void CDataCacheCore::SetVideoDimensions(int width, int height)')]:
        body+=exact(p,a,b,first,b'}')+b"\n"
    lines.append("stage header sha256="+hashlib.sha256(hdr).hexdigest())
    lines.append("stage body sha256="+hashlib.sha256(body).hexdigest())
    lines.append("bounded declarations only, selected original method bodies exact; two override specifiers omitted in local declaration; original hardware interface, never instantiate fake hardware; no Open/GetFormat/AdvancedSettings.")
    (stage/"kodi_metadata_original.h").write_bytes(hdr)
    (stage/"kodi_metadata_original.cpp").write_bytes(body)
    (stage/"metadata-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_METADATA_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
