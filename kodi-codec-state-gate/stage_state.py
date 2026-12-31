#!/usr/bin/env python3
"""Aggiunge solamente metodi Kodi originali e dichiarazioni del gate limitato."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import subprocess

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("picture_stage",ROOT/"kodi-picture-gate/stage_picture.py")
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
PIN=base.PIN
PRIOR={
    "kodi-picture-gate/stage_picture.py":"66503878d9ae914f4406c2c873b7ed64bef602f7",
    "kodi-picture-gate/source/main.cpp":"bf89c862ad684fde2a3fb512eea6ea09af903f12",
    "kodi-picture-gate/source/picture_bridge.c":"e3db0dcd32e733b3a5ca2e81f4b69312209e2662",
    "kodi-picture-gate/source/picture_bridge.h":"4bd9c3aa110bb2ea33534c3b57208e9132af06ab",
}
DVD_RESOURCE="xbmc/cores/VideoPlayer/DVDResource.h"
RESOURCE_SHA="56a1e758cfebaf80d152e47522e2aabf2f81dab1"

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
    dh=p+"DVDVideoCodec.h"
    fh=p+"DVDVideoCodecFFmpeg.h"
    fc=p+"DVDVideoCodecFFmpeg.cpp"
    # Enum ed interfaccia originali, nessuna implementazione HW fittizia.
    decl=b'#include "cores/VideoPlayer/DVDResource.h"\n'
    decl+=b"// Solo il tipo di ritorno originale, non la classe codec completa.\nclass CDVDVideoCodec\n{\npublic:\n"
    decl+=exact(dh,117,128,b"enum VCReturn",b"};")+b"};\n"
    decl+=exact(dh,250,265,b"// callback interface for ffmpeg hw accelerators",b"};")
    needle=b"class CDVDVideoCodecFFmpeg\n"
    if prior_header.count(needle)!=1:raise ValueError("Dichiarazione precedente non trovata")
    hdr=prior_header.replace(needle,decl+b"\n"+needle)
    needle=b"  bool GetPictureCommon(VideoPicture* pVideoPicture);\n"
    fields=exact(fh,86,87,b"IHardwareDecoder *m_pHardware = nullptr;",b"int m_iLastKeyframe = 0;")
    fields+=exact(fh,94,94,b"int m_droppedFrames = 0;",b"int m_droppedFrames = 0;")
    if hdr.count(needle)!=1:raise ValueError("Dichiarazione metodo precedente non trovata")
    hdr=hdr.replace(needle,needle+b"""  unsigned GetConvergeCount();
  unsigned GetAllowedReferences();
  bool GetCodecStats(double& pts, int& droppedFrames, int& skippedPics);
  void SetCodecControl(int flags);
"""+fields)
    body=prior_body+b"\n"+exact(fc,1330,1396,b"unsigned CDVDVideoCodecFFmpeg::GetConvergeCount()",b"}")+b"\n"
    return hdr,body,report

def bridge(prior):
    # Copia diagnostica del bridge, solo nomi e marker per evitare duplicati
    # nella precedente sequenza 48. Il decoder e tutti i controlli restano identici.
    pairs=((b"#define main KodiPicturePreviousMp4GateMain",b"#define main KodiStatePreviousMp4GateMain"),
           (b'#include "picture_bridge.h"',b'#include "state_bridge.h"'),
           (b"KodiDecodeToPicture",b"KodiDecodeToState"),
           (b"KODI_WIIU_PICTURE_",b"KODI_WIIU_CODEC_STATE_"),
           (b"KODI_PICTURE_TRACE",b"KODI_CODEC_STATE_TRACE"))
    for old,new in pairs:
        if old not in prior:raise ValueError("Bridge source pin incoerente")
        prior=prior.replace(old,new)
    return prior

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
    blobs[DVD_RESOURCE]=RESOURCE_SHA
    upstream=base.verified(src,blobs)
    previous=base.verified(ROOT,PRIOR)
    hdr,body,old_report=base.stage(upstream)
    # I file generati dal gate precedente devono essere quelli esatti.
    header=out/"kodi_picture_original.h"
    methods=out/"kodi_picture_original.cpp"
    if header.read_bytes()!=hdr or methods.read_bytes()!=body:raise ValueError("Stage precedente non identico")
    new_header,new_body,report=stage(upstream,hdr,body)
    header.write_bytes(new_header)
    methods.write_bytes(new_body)
    copied=bridge(previous["kodi-picture-gate/source/picture_bridge.c"])
    # Copia verificata, non modifica i sorgenti del gate precedente.
    target=ROOT/"kodi-codec-state-gate/source/state_bridge.c"
    if target.read_bytes()!=copied:raise ValueError("Bridge addizionale differisce da sola rinomina")
    previous_main=previous["kodi-picture-gate/source/main.cpp"]
    entry=b"\nint main()\n{"
    if previous_main.count(entry)!=1:raise ValueError("Entry precedente ambiguo")
    renamed=previous_main.replace(entry,b"\nint KodiPreviousPictureGateMain()\n{")
    if (ROOT/"kodi-codec-state-gate/source/previous_picture.inc").read_bytes()!=renamed:
        raise ValueError("Gate precedente non identico salvo entrypoint")
    lines=[f"source={PIN}",f"blob {RESOURCE_SHA} {DVD_RESOURCE}"]
    lines += [f"prior {sha} {p}" for p,sha in PRIOR.items()]+report
    lines += ["stage header sha256="+hashlib.sha256(new_header).hexdigest(),
              "stage methods sha256="+hashlib.sha256(new_body).hexdigest(),
              "bridge rename-only sha256="+hashlib.sha256(copied).hexdigest(),
              "Bounded ABI; no AddData, GetPicture, Reset, ServiceBroker or secondary hardware object."]
    (out/"codec-state-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_CODEC_STATE_SOURCE_STAGE_PASS")

if __name__=="__main__":
    main()
