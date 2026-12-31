#!/usr/bin/env python3
"""Stage SetFilters originale con impostazioni Kodi reali e CRenderInfo."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import subprocess
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("filter_core_stage",ROOT/"kodi-filter-core-gate/stage_filter_core.py")
core=importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
add=core.add
previous=core.previous
base=core.base
PIN=base.PIN
NEW_BLOBS={
    "xbmc/cores/VideoSettings.h":"a7135da5d8734e9f7ce89770c82196da71081691",
    "xbmc/cores/VideoSettings.cpp":"ec474b3ff95dd65664a99e0bb113b6adf34fcb63",
    "xbmc/utils/Map.h":"17af54548f6d028dc168eeb8b3c8076af278f5cd",
    "xbmc/cores/VideoPlayer/VideoRenderers/RenderInfo.h":"40a1d32458d68cf7354015249482c30c99d9893a",
    "xbmc/cores/IPlayer.h":"9b04674c415735b61e21bd644260c2b4dc396ee4",
    "xbmc/cores/IPlayerCallback.h":"3c1d99b48185ec983c69b4428c25c627b2708667",
    "xbmc/cores/MenuType.h":"221d59d6cd1964a183bdd0d4883127f724843e87",
    "xbmc/utils/Geometry.h":"ba79b851e46634ee65cc6243443ac5fefcc3c2a1",
}
PRIOR={
    "kodi-filter-core-gate/stage_filter_core.py":"373fc57b1265b2e610f8fb986555b206b01255e0",
    "kodi-filter-core-gate/source/main.cpp":"1221a4c52c11355a1cad88f44333caf8540c2de6",
    "kodi-filter-core-gate/source/filter_fixture.c":"420f7ab9f563bd8e162eddf73075e1c80a4fe3c4",
    "kodi-filter-core-gate/source/filter_fixture.h":"f6946613f06c79d140b73b6a216777ca39266d9c",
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
    def insert(hay,needle,value):
        if hay.count(needle)!=1:raise ValueError("Stage precedente non corrispondente "+repr(needle))
        return hay.replace(needle,value)
    p="xbmc/cores/VideoPlayer/"
    h=p+"DVDCodecs/Video/DVDVideoCodecFFmpeg.h"; c=p+"DVDCodecs/Video/DVDVideoCodecFFmpeg.cpp"
    dh="xbmc/cores/DataCacheCore.h";dc="xbmc/cores/DataCacheCore.cpp"
    ph=p+"Process/ProcessInfo.h";pc=p+"Process/ProcessInfo.cpp"
    stream=p+"Interface/StreamInfo.h"
    hdr=insert(prior_header, exact(stream,33,39,b"enum class StreamHdrType",b"};"),
        b'#include "cores/VideoPlayer/Interface/StreamInfo.h"\n#include "cores/VideoSettings.h"\n#include "cores/VideoPlayer/VideoRenderers/RenderInfo.h"\n#include <list>\n')
    needle=b"class CDataCacheCore\n{\npublic:\n"
    hdr=insert(hdr,needle,needle+exact(dh,53,53,b"void SetVideoInterlaced(bool isInterlaced);",b"void SetVideoInterlaced(bool isInterlaced);")+exact(dh,59,59,b"bool IsVideoInterlaced();",b"bool IsVideoInterlaced();"))
    needle=b"class CProcessInfo\n{\npublic:\n"
    declarations=exact(ph,51,58,b"void SetVideoInterlaced(bool interlaced);",b"EINTERLACEMETHOD GetDeinterlacingMethodDefault() const;")
    declarations+=exact(ph,79,79,b"void UpdateRenderInfo(CRenderInfo &info);",b"void UpdateRenderInfo(CRenderInfo &info);")
    declarations+=exact(ph,118,119,b"CVideoSettings GetVideoSettings();",b"void SetVideoSettings(CVideoSettings &settings);")
    hdr=insert(hdr,needle,needle+declarations)
    needle=b"m_dataCache(cache), m_videoDAR(0.0f) {}"
    # Stato iniziale dichiarato nel gate, non costruttore ABI ProcessInfo completo.
    hdr=insert(hdr,needle,b"m_dataCache(cache), m_videoDAR(0.0f), m_videoIsInterlaced(false), m_deintMethods{VS_INTERLACEMETHOD_NONE}, m_deintMethodDefault(VS_INTERLACEMETHOD_NONE) {}")
    needle=b"  mutable CCriticalSection m_videoCodecSection;\n"
    fields=exact(ph,137,139,b"bool m_videoIsInterlaced;",b"EINTERLACEMETHOD m_deintMethodDefault;")
    fields+=exact(ph,152,152,b"CCriticalSection m_renderSection;",b"CCriticalSection m_renderSection;")
    fields+=exact(ph,154,154,b"CRenderInfo m_renderInfo;",b"CRenderInfo m_renderInfo;")
    fields+=exact(ph,177,178,b"CCriticalSection m_settingsSection;",b"CVideoSettings m_videoSettings;")
    hdr=insert(hdr,needle,fields+needle)
    if not hdr.endswith(b"};\n"):raise ValueError("Classe codec gate non corrispondente")
    hdr=hdr[:-3]+exact(h,55,55,b"void SetFilters();",b"void SetFilters();")+exact(h,68,68,b"std::string m_filters_next;",b"std::string m_filters_next;")+exact(h,82,82,b"int m_iOrientation = 0;// orientation of the video in degrees counter clockwise",b"int m_iOrientation = 0;// orientation of the video in degrees counter clockwise")+b"};\n"
    body=prior_body+b"\n"+exact(dc,197,207,b"void CDataCacheCore::SetVideoInterlaced(bool isInterlaced)",b"}")+b"\n"
    body+=exact(pc,225,297,b"void CProcessInfo::SetVideoInterlaced(bool interlaced)",b"}")+b"\n"
    body+=exact(pc,433,444,b"void CProcessInfo::UpdateRenderInfo(CRenderInfo &info)",b"}")+b"\n"
    body+=exact(pc,682,686,b"CVideoSettings CProcessInfo::GetVideoSettings()",b"}")+b"\n"
    body+=exact(pc,694,698,b"void CProcessInfo::SetVideoSettings(CVideoSettings &settings)",b"}")+b"\n"
    body+=exact(c,56,63,b"enum EFilterFlags {",b"};")+b"\n"
    body+=exact(c,485,539,b"void CDVDVideoCodecFFmpeg::SetFilters()",b"}")+b"\n"
    return hdr,body,report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path);parser.add_argument("stage",type=Path)
    args=parser.parse_args();src=args.source.resolve();out=args.stage.resolve()
    rev=subprocess.check_output(["git","-c","safe.directory="+str(src),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=PIN:raise ValueError("Kodi source non corrispondente")
    blobs=dict(base.BLOBS);blobs[previous.DVD_RESOURCE]=previous.RESOURCE_SHA
    blobs.update(add.NEW_BLOBS);blobs.update(NEW_BLOBS)
    upstream=base.verified(src,blobs);base.verified(ROOT,PRIOR)
    hdr,body,_=base.stage(upstream)
    hdr,body,_=previous.stage(upstream,hdr,body)
    hdr,body,_=add.stage(upstream,hdr,body)
    hdr,body,_=core.stage(upstream,hdr,body)
    header=out/"kodi_picture_original.h";methods=out/"kodi_picture_original.cpp"
    if header.read_bytes()!=hdr or methods.read_bytes()!=body:raise ValueError("Stage FilterCore precedente non identico")
    new_header,new_body,report=stage(upstream,hdr,body)
    header.write_bytes(new_header);methods.write_bytes(new_body)
    lines=["source="+PIN]+[f"blob {sha} {p}" for p,sha in NEW_BLOBS.items()]
    lines += [f"prior {sha} {p}" for p,sha in PRIOR.items()]+report
    lines += ["stage header sha256="+hashlib.sha256(new_header).hexdigest(),
              "stage methods sha256="+hashlib.sha256(new_body).hexdigest(),
              "Original SetFilters/ProcessInfo methods and full real CVideoSettings.cpp/CRenderInfo; bounded declarations, no GetPicture or settings service."]
    (out/"setfilters-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_SET_FILTERS_SOURCE_STAGE_PASS")
if __name__=="__main__":
    main()
