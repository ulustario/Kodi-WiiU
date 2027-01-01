#!/usr/bin/env python3
"""Stage CGUIInfoLabel originale per CGUIImage; confini espliciti dei provider."""
import hashlib,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
pins={"guilib/guiinfo/GUIInfoLabel.cpp":"9973b44a94282db965170d2cb949fde4de8c073a","guilib/guiinfo/GUIInfoLabel.h":"fd5da50154c047fb2e5892704572a4fcb5dd505e","guilib/GUIListItem.h":"429a31af3bfe5f709ce650d901e90146df889dd5","utils/StringUtils.cpp":"2c77e58ebd70a151a6739fb5227a2bd8d72243cd","utils/StringUtils.h":"65471f9725001d870797cfb0c56e9c3bc05d17da","interfaces/info/Info.h":"e454e3c33fc21a469b9267e78b3009a4bb72c9d2"}
proof=[];original={}
for path,sha in pins.items():
 raw=(src/"xbmc"/path).read_bytes()
 if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=sha:raise ValueError(path)
 original[path]=raw.decode();proof.append("original "+path+" "+hashlib.sha256(raw).hexdigest())
def edit(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError((a,n,s.count(a)))
 return s.replace(a,b)
def pick(s,a,b):
 if s.count(a)!=1 or s.count(b)!=1:raise ValueError(a)
 v=s[s.index(a):s.index(b)];proof.append("exact "+a+" "+hashlib.sha256(v.encode()).hexdigest());return v
def emit(p,s):
 (out/p).write_text(s);proof.append("staged "+p+" "+hashlib.sha256(s.encode()).hexdigest())
s=original["guilib/guiinfo/GUIInfoLabel.cpp"]
for a in ("FileItem.h","GUIInfoManager.h","ServiceBroker.h","addons/Skin.h","games/GameServices.h","guilib/GUIComponent.h","guilib/LocalizeStrings.h","utils/log.h"):s=edit(s,'#include "'+a+'"\n','')
s=edit(s,'#include "guilib/guiinfo/GUIInfoLabel.h"','#include "guilib/guiinfo/GUIInfoLabel.h"\n#include "label_boundary.hpp"\n#include "kodi_clog_original.h"\n#include <cstring>\n#include <cstdlib>')
s=edit(s,"  CGUIInfoManager& infoMgr = CServiceBroker::GetGUI()->GetInfoManager();\n","",3)
s=edit(s,"infoMgr.GetImage(portion.m_info, context, fallback)","kodi_label::Info(portion.m_info,context,fallback,true)")
s=edit(s,"infoMgr.GetLabel(portion.m_info, context, fallback)","kodi_label::Info(portion.m_info,context,fallback,false)")
s=edit(s,"infoMgr.GetItemImage(item, 0, portion.m_info, fallback)","kodi_label::Item(item,0,portion.m_info,fallback,true)")
s=edit(s,"infoMgr.GetItemLabel(static_cast<const CFileItem*>(item), 0, portion.m_info, fallback)","kodi_label::Item(item,0,portion.m_info,fallback,false)")
s=edit(s,"g_localizeStringsTemp.Get(atoi(str.c_str()))","kodi_label::Localize(atoi(str.c_str()),true)")
s=edit(s,"g_localizeStrings.Get(atoi(str.c_str()))","kodi_label::Localize(atoi(str.c_str()),false)")
s=edit(s,"g_localizeStrings.GetAddonString(addonid, stringid)","kodi_label::Addon(addonid,stringid)")
s=edit(s,"CServiceBroker::GetGameServices().TranslateFeature(controllerId, featureName)","kodi_label::Feature(controllerId,featureName)")
s=edit(s,"infoMgr.TranslateSkinVariableString(params[0], context)","kodi_label::Translate(params[0],context,true)")
s=edit(s,"infoMgr.RegisterSkinVariableString(g_SkinInfo->CreateSkinVariable(params[0], context))","kodi_label::RegisterVariable(params[0],context)")
s=edit(s,"infoMgr.TranslateString(params[0])","kodi_label::Translate(params[0],INFO::DEFAULT_CONTEXT,false)")
if "CServiceBroker::" in s or "infoMgr." in s:raise ValueError("servizio residuo")
emit("GUIInfoLabel-original.cpp",s)
s=original["utils/StringUtils.cpp"]
# Replace viene già compilato dal CLog originale; non duplicare il simbolo.
v=pick(s,"std::vector<std::string> StringUtils::Split(const std::string& input, const std::string& delimiter","std::vector<std::string> StringUtils::Split(const std::string& input, const char")
v+=pick(s,"int StringUtils::FindEndBracket","void StringUtils::WordToDigits")
emit("label-string-utils.cpp","".join(s.splitlines(keepends=True)[:8])+'#include "utils/StringUtils.h"\n'+v)
(out/"label-source-proof.txt").write_text("\n".join(proof)+"\n")
