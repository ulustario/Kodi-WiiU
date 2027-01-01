#!/usr/bin/env python3
"""Stage CGUIImage originale e metodi mancanti del vero CGUITexture."""
import hashlib,sys
from pathlib import Path
src,out,canonical=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
pins={"guilib/GUIImage.cpp":"9b7ad23de55a72c13837f35d86f02b957b994e99","guilib/GUIImage.h":"e9e934767f8cb094ff08340c13df15a223dae909","guilib/GUIControl.h":"4cedee07612dd0abcba6fde1ffd1be25cab4c901","guilib/GUITexture.cpp":"7f2f51dbbc694aff25a1d1648301a28411b558e2","utils/StringUtils.cpp":"2c77e58ebd70a151a6739fb5227a2bd8d72243cd"}
proof=[];original={}
for path,sha in pins.items():
 raw=(src/"xbmc"/path).read_bytes()
 if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=sha:raise ValueError(path)
 original[path]=raw.decode();proof.append("original "+path+" "+hashlib.sha256(raw).hexdigest())
def pick(s,a,b):
 if s.count(a)!=1 or s.count(b)!=1:raise ValueError(a)
 v=s[s.index(a):s.index(b)];proof.append("exact "+a+" "+hashlib.sha256(v.encode()).hexdigest());return v
def edit(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError(a)
 return s.replace(a,b)
def emit(p,s):
 (out/p).write_text(s);proof.append("staged "+p+" "+hashlib.sha256(s.encode()).hexdigest())
# Stessi header fisici del vero CGUITexture e CGUIInfoColor del gate GL.
for name in ("GUIImage.h","GUIControl.h"):
 data=original["guilib/"+name]
 if name=="GUIControl.h":
  data=edit(data,'#include <vector>','#include <vector>\n#include <map>')
 target=canonical/"guilib"/name;target.write_text(data)
 proof.append("canonical "+name+" "+hashlib.sha256(data.encode()).hexdigest())
s=original["guilib/GUIImage.cpp"]
s=edit(s,'#include "GUIImage.h"','#include "GUIAction.h"\n#include "GUIImage.h"\n#include "texture_platform.hpp"\n#include <cmath>')
s=edit(s,'#include "utils/log.h"','#include "kodi_clog_original.h"')
s=edit(s,"CServiceBroker::GetWinSystem()->GetGfxContext().GetFPS()","kodi_texture_platform::Context().GetFPS()")
if "CServiceBroker::" in s:raise ValueError("servizio residuo")
emit("GUIImage-original.cpp",s)
s=original["guilib/GUITexture.cpp"]
v=pick(s,"bool CGUITexture::SetDiffuseColor","bool CGUITexture::ReadyToRender")
v+=pick(s,"void CGUITexture::SetUseCache","void CGUITexture::ResetAnimState")
emit("GUITexture-image-original.cpp","".join(s.splitlines(keepends=True)[:8])+'#include "guilib/GUITexture.h"\n'+v)
s=original["utils/StringUtils.cpp"]
# Split e Replace sono già presenti nel manager/CLog originali: un solo simbolo.
v=pick(s,"int StringUtils::FindEndBracket","void StringUtils::WordToDigits")
emit("label-bracket-original.cpp","".join(s.splitlines(keepends=True)[:8])+'#include "utils/StringUtils.h"\n'+v)
(out/"image-source-proof.txt").write_text("\n".join(proof)+"\n")
