#!/usr/bin/env python3
"""Stage CGUIControl originale; servizi non collegati sono confini espliciti."""
import hashlib,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
pins={
"guilib/GUIControl.cpp":"689c55f25798a1f7ff56d006ef18854397268076",
"guilib/GUIControl.h":"4cedee07612dd0abcba6fde1ffd1be25cab4c901",
"guilib/GUIListItem.h":"429a31af3bfe5f709ce650d901e90146df889dd5",
"guilib/DirtyRegion.h":"51af101b10268734a8fc05e3b3239ab20a7bfe79",
"guilib/guiinfo/GUIInfoBool.cpp":"2f6b4f9dc69acceaa7661ea9d7471d0bbba173a5",
"guilib/guiinfo/GUIInfoBool.h":"19136848711d7aee7f5a3e383d1cfc46cd9f0979",
"guilib/guiinfo/GUIInfoColor.cpp":"c20326d6ecaecd6202552ff7ee90140e3ccff79b",
"guilib/guiinfo/GUIInfoColor.h":"a71104787d641ddc73dbd52b5dabafe9d0f8ae3f",
"input/mouse/MouseEvent.h":"90e74a1775d7176461580bc078b1bd9b472b3bee",
"input/mouse/MouseStat.h":"fe5f4c9091d5a6719171c1ddccfc3562508b1a9f",
"guilib/VisibleEffect.cpp":"ef953a9537ebfc63823f16f07a7e5e2699b96cc9",
"interfaces/info/InfoBool.cpp":"5545811c3eb710ae513cdd59a139d8d768b85587",
"interfaces/info/Info.h":"e454e3c33fc21a469b9267e78b3009a4bb72c9d2",
"interfaces/info/InfoBool.h":"a4bf0b4a84fe3d826e1f88a20bef0c77e1928b42",
}
proof=[];original={}
for path,sha in pins.items():
 raw=(src/"xbmc"/path).read_bytes()
 if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=sha:raise ValueError(path)
 original[path]=raw.decode();proof.append("original "+path+" "+hashlib.sha256(raw).hexdigest())
def edit(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError((a,n,s.count(a)))
 return s.replace(a,b)
def emit(name,data):
 (out/name).write_text(data);proof.append("staged "+name+" "+hashlib.sha256(data.encode()).hexdigest())
def pick(s,a,b):
 if s.count(a)!=1 or s.count(b)!=1:raise ValueError(a)
 v=s[s.index(a):s.index(b)];proof.append("exact "+a+" "+hashlib.sha256(v.encode()).hexdigest());return v
s=original["guilib/GUIControl.cpp"]
for a in ("GUIComponent.h","GUIControlProfiler.h","GUIInfoManager.h","GUITexture.h","GUIWindowManager.h","ServiceBroker.h","input/InputManager.h","input/mouse/MouseStat.h","utils/log.h"):
 s=edit(s,'#include "'+a+'"\n','')
s=edit(s,'#include "GUIControl.h"','#include "GUIControl.h"\n#include "control_boundary.hpp"\n#include "kodi_clog_original.h"\n#include "mouse-state-original.h"\n#include "interfaces/info/Info.h"')
n=s.count("CServiceBroker::GetWinSystem()->GetGfxContext()")
s=edit(s,"CServiceBroker::GetWinSystem()->GetGfxContext()","kodi_control::Graphics()",n)
s=edit(s,"GUIPROFILER_RENDER_BEGIN(this)","kodi_control::Profile(this,true)")
s=edit(s,"GUIPROFILER_RENDER_END(this)","kodi_control::Profile(this,false)")
s=edit(s,"CGUITexture::DrawQuad(","kodi_control::DrawQuad(")
s=edit(s,"  CGUIWindow *pWindow = CServiceBroker::GetGUI()->GetWindowManager().GetWindow(GetParentID());\n  if (pWindow)\n    return pWindow->OnMessage(message);\n  return CServiceBroker::GetGUI()->GetWindowManager().SendMessage(message);","  const auto direct = kodi_control::SendToParentWindow(GetParentID(),message);\n  if (direct.has_value())\n    return *direct;\n  return kodi_control::SendToWindowManager(message);")
s=edit(s,"CServiceBroker::GetGUI()->GetInfoManager().Register(expression, GetParentID())","kodi_control::Register(expression,GetParentID())",2)
s=edit(s,"CServiceBroker::GetInputManager().GetMouseState()","kodi_control::GetMouseState()")
s=edit(s,"CServiceBroker::GetInputManager().SetMouseState(MOUSE_STATE_FOCUS)","kodi_control::SetMouseState(MOUSE_STATE_FOCUS)")
if "CServiceBroker::" in s:raise ValueError("servizio residuo")
emit("GUIControl-original.cpp",s)
s=original["guilib/guiinfo/GUIInfoBool.cpp"]
for a in ("GUIInfoManager.h","ServiceBroker.h","guilib/GUIComponent.h"):s=edit(s,'#include "'+a+'"\n','')
s=edit(s,'#include "guilib/guiinfo/GUIInfoBool.h"','#include "guilib/guiinfo/GUIInfoBool.h"\n#include "control_boundary.hpp"')
s=edit(s,"CServiceBroker::GetGUI()->GetInfoManager().Register(expression, context)","kodi_control::Register(expression,context)")
emit("GUIInfoBool-original.cpp",s)
s=original["guilib/guiinfo/GUIInfoColor.cpp"]
# La classe non necessita Parse nel percorso controllo-base; si conserva Update,
# distinguendo il confine concreto item/label e la conversione colore dal controllo.
v=pick(s,"bool CGUIInfoColor::Update","void CGUIInfoColor::Parse")
v=edit(v,"CServiceBroker::GetGUI()->GetInfoManager().GetItemLabel(\n        static_cast<const CFileItem*>(item), 0, m_info)","kodi_control::ItemLabel(item,0,m_info)")
v=edit(v,"CServiceBroker::GetGUI()->GetInfoManager().GetLabel(m_info, INFO::DEFAULT_CONTEXT)","kodi_control::Label(m_info,INFO::DEFAULT_CONTEXT)")
v=edit(v,"CServiceBroker::GetGUI()->GetColorManager().GetColor(infoLabel)","kodi_control::Color(infoLabel)")
notice="".join(s.splitlines(keepends=True)[:8])
emit("GUIInfoColor-original.cpp",notice+'#include "guilib/guiinfo/GUIInfoColor.h"\n#include "interfaces/info/Info.h"\n#include "control_boundary.hpp"\nusing namespace KODI::GUILIB::GUIINFO;\n'+v)
s=original["guilib/VisibleEffect.cpp"]
v=pick(s,"bool CAnimation::CheckCondition()","void CAnimation::Create(const TiXmlElement")
emit("animation-condition-original.cpp","".join(s.splitlines(keepends=True)[:8])+'#include "VisibleEffect.h"\n#include "interfaces/info/Info.h"\n'+v)
s=original["input/mouse/MouseStat.h"]
emit("mouse-state-original.h","".join(s.splitlines(keepends=True)[:8])+"#pragma once\n"+pick(s,"enum MOUSE_STATE","enum MOUSE_BUTTON"))
(out/"control-source-proof.txt").write_text("\n".join(proof)+"\n")
