#!/usr/bin/env python3
"""Staging Shader.cpp originale con soli confini VFS/log/diagnostica espliciti."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={"xbmc/guilib/Shader.cpp":"5791efdd25a4755aba0077ca52f539713994736b",
       "xbmc/guilib/Shader.h":"d86ca2b79b494e35c69314128f5ef597e777a77f"}
EDITS=[
  [
    "#include \"ServiceBroker.h\"\n#include \"filesystem/File.h\"\n#include \"rendering/RenderSystem.h\"\n#include \"utils/GLUtils.h\"\n#include \"utils/StringUtils.h\"\n#include \"utils/log.h\"\n",
    "#include \"shader_platform.hpp\"\n",
    1
  ],
  [
    "using namespace XFILE;\n",
    "using namespace kodi_shader_platform;\n",
    1
  ],
  [
    "  CFileStream file;\n\n  std::string path = \"special://xbmc/system/shaders/\";\n  path += CServiceBroker::GetRenderSystem()->GetShaderPath(filename);\n  path += filename;\n  if(!file.Open(path))",
    "  if(!ReadShaderFile(filename, m_source))",
    1
  ],
  [
    "  getline(file, m_source, '\\0');\n",
    "",
    1
  ],
  [
    "  CFileStream file;\n  std::string temp;\n\n  std::string path = \"special://xbmc/system/shaders/\";\n  path += CServiceBroker::GetRenderSystem()->GetShaderPath(filename);\n  path += filename;\n  if(!file.Open(path))",
    "  std::string temp;\n  if(!ReadShaderFile(filename, temp))",
    2
  ],
  [
    "  getline(file, temp, '\\0');\n",
    "",
    2
  ],
  [
    "StringUtils::Split",
    "kodi_shader_platform::Split",
    1
  ],
  [
    "StringUtils::Format",
    "kodi_shader_platform::Format",
    1
  ],
  [
    "StringUtils::Join",
    "kodi_shader_platform::Join",
    1
  ],
  [
    "CLog::Log",
    "kodi_shader_platform::Log",
    24
  ]
]

def stage(kodi,destination,original_manifest,staged_manifest):
    if subprocess.check_output(["git","-C",str(kodi),"rev-parse","HEAD"]).decode().strip()!=PIN:
        raise ValueError("Pin Kodi inatteso")
    original=[];staged=[]
    for path,blob in BLOBS.items():
        raw=(kodi/path).read_bytes()
        if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=blob:
            raise ValueError("Blob originale inatteso: "+path)
        original.append(hashlib.sha256(raw).hexdigest()+"  "+path+"\n")
        data=raw
        if path.endswith(".cpp"):
            for old,new,count in EDITS:
                old,new=old.encode(),new.encode()
                if data.count(old)!=count:raise ValueError("Ancora Shader.cpp inattesa")
                data=data.replace(old,new)
        relative=path.removeprefix("xbmc/")
        target=destination/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
        staged.append(hashlib.sha256(data).hexdigest()+"  "+relative+"\n")
    original_manifest.write_text("".join(original))
    staged_manifest.write_text("".join(staged))
    print("KODI_SHADER_CLASS_ORIGINAL_STAGE_PASS (confini piattaforma dichiarati)")

if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("Uso: original_shader_class.py KODI OUT ORIGINAL_SHA STAGED_SHA")
    stage(*(Path(x) for x in sys.argv[1:]))
