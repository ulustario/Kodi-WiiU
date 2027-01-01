#!/usr/bin/env python3
"""Stage CGUIAction originale e IsInteger con confini servizio espliciti."""
import hashlib,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
pins={"guilib/GUIAction.cpp":"e14df2e9b5da515ffb4799db46b567f87b4aaf3a","guilib/GUIAction.h":"71a8f0e6733c8fd9c143377f39d728cf6083caa1","interfaces/info/Info.h":"e454e3c33fc21a469b9267e78b3009a4bb72c9d2","utils/StringUtils.cpp":"2c77e58ebd70a151a6739fb5227a2bd8d72243cd"}
proof=[];original={}
for path,sha in pins.items():
 raw=(src/"xbmc"/path).read_bytes()
 if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=sha:raise ValueError(path)
 original[path]=raw.decode();proof.append("original "+path+" "+hashlib.sha256(raw).hexdigest())
def edit(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError(a)
 return s.replace(a,b)
s=original["guilib/GUIAction.cpp"]
s=edit(s,'#include "GUIComponent.h"\n#include "GUIInfoManager.h"\n#include "GUIWindowManager.h"\n#include "ServiceBroker.h"','#include "gui_action_dispatch.hpp"\n#include "GUIMessage.h"\n#include "interfaces/info/Info.h"')
s=edit(s,"  CGUIInfoManager& infoMgr = CServiceBroker::GetGUI()->GetInfoManager();\n","",3)
s=edit(s,"infoMgr.EvaluateBool(i.GetCondition(), 0, item)","kodi_gui_action::Evaluate(i.GetCondition(),0,item)")
s=edit(s,"infoMgr.EvaluateBool(i.GetCondition(), INFO::DEFAULT_CONTEXT)","kodi_gui_action::Evaluate(i.GetCondition(),INFO::DEFAULT_CONTEXT,{})",2)
s=edit(s,"CServiceBroker::GetGUI()->GetWindowManager().SendThreadMessage(msg)","kodi_gui_action::Send(msg,true)")
s=edit(s,"CServiceBroker::GetGUI()->GetWindowManager().SendMessage(msg)","kodi_gui_action::Send(msg,false)")
(out/"GUIAction-native.cpp").write_text(s);proof.append("staged GUIAction SHA256 "+hashlib.sha256(s.encode()).hexdigest())
s=original["utils/StringUtils.cpp"];a="bool StringUtils::IsInteger";b="int StringUtils::asciidigitvalue"
if s.count(a)!=1 or s.count(b)!=1:raise ValueError(a)
body=s[s.index(a):s.index(b)];proof.append("exact IsInteger SHA256 "+hashlib.sha256(body.encode()).hexdigest())
(out/"integer_original.cpp").write_text("".join(s.splitlines(keepends=True)[:8])+'#include "utils/StringUtils.h"\n#include <cctype>\n'+body)
(out/"gui-action-source-proof.txt").write_text("\n".join(proof)+"\n")
