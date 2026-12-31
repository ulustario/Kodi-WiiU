#!/usr/bin/env python3
"""Staging CGLShader.cpp originale, soli due accessi ai servizi sostituiti."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={"xbmc/rendering/gl/GLShader.cpp":"e91af97b562c45ea5d486da5fe0d6f7558f9bb39",
       "xbmc/rendering/gl/GLShader.h":"d5b82f3a075b78658c05dcf94000471ceadc7142"}
EDITS=[
 ('#include "ServiceBroker.h"\n#include "rendering/MatrixGL.h"\n#include "rendering/RenderSystem.h"\n#include "utils/log.h"\n#include "windowing/GraphicContext.h"\n',
  '#include "real_shader_platform.hpp"\n#include "rendering/MatrixGL.h"\n'),
 ('CServiceBroker::GetWinSystem()->GetGfxContext().GetGUIMatrix()', 'kodi_real_shader_platform::GuiMatrix()'),
 ('CServiceBroker::GetRenderSystem()->GetViewPort(viewPort);', 'kodi_real_shader_platform::GetViewPort(viewPort);')
]
def adapt(path,raw):
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=BLOBS[path]:
        raise ValueError("Blob originale inatteso "+path)
    data=raw
    if path.endswith(".cpp"):
        for old,new in EDITS:
            old,new=old.encode(),new.encode()
            if data.count(old)!=1:raise ValueError("Ancora GLShader inattesa")
            data=data.replace(old,new,1)
    return data

def stage(kodi,destination,original_manifest,staged_manifest):
    if subprocess.check_output(["git","-C",str(kodi),"rev-parse","HEAD"]).decode().strip()!=PIN:
        raise ValueError("Pin Kodi inatteso")
    original=[];staged=[]
    for path in BLOBS:
        raw=(kodi/path).read_bytes()
        original.append(hashlib.sha256(raw).hexdigest()+"  "+path+"\n")
        data=adapt(path,raw)
        relative=path.removeprefix("xbmc/")
        target=destination/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
        staged.append(hashlib.sha256(data).hexdigest()+"  "+relative+"\n")
    original_manifest.write_text("".join(original))
    staged_manifest.write_text("".join(staged))
    print("KODI_REAL_SHADER_ORIGINAL_STAGE_PASS (confini espliciti)")

if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("Uso: original_real_shader.py KODI OUT ORIGINAL_SHA STAGED_SHA")
    stage(*(Path(x) for x in sys.argv[1:]))
