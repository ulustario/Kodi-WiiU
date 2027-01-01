#!/usr/bin/env python3
"""Stage source-first del keymapper touch e del ramo originale XBMC_TOUCH."""
from pathlib import Path
import hashlib,sys
source,out=map(Path,sys.argv[1:]);src=source/"xbmc";out.mkdir(parents=True,exist_ok=True)
pins={"guilib/WindowIDs.h":"8c4884205a0665db21117ee8fb5033ed19eb1983","input/InputManager.cpp":"26641f64f2e5efede229de38c6ffb025f42d7601","input/WindowTranslator.h":"56437bb71ff3b2c04bf84062d4813e742e45a086","input/WindowTranslator.cpp":"c8c48374ce6243d308800cbad99a9bae1789bd4b","input/keymaps/interfaces/IKeyMapper.h":"728a859e24b33f2921779d41a12e08ce16dc276b","input/keymaps/touch/TouchTranslator.h":"c2c97bd99aef9eca220a4e6fa0cda4f35f7c8f10","input/keymaps/touch/TouchTranslator.cpp":"4d6f007e900c483597b4e7943af411d54e60deb4"}
proof=[];original={}
for path,sha in pins.items():
 data=(src/path).read_bytes()
 if hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=sha:raise ValueError(path)
 original[path]=data.decode();proof.append("original "+path+" "+hashlib.sha256(data).hexdigest())
def pick(s,a,b):
 if s.count(a)!=1 or s.count(b)!=1:raise ValueError(a)
 v=s[s.index(a):s.index(b)];proof.append("exact "+a.splitlines()[0]+" sha256="+hashlib.sha256(v.encode()).hexdigest());return v
def edit(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError(a)
 return s.replace(a,b)
s=original["input/WindowTranslator.cpp"]
fallback=pick(s,"struct FallbackWindowMapping","} // anonymous namespace")
body=pick(s,"int CWindowTranslator::GetFallbackWindow","CWindowTranslator::WindowMapByID CWindowTranslator::CreateWindowMappingByID")
a="int CWindowTranslator::GetVirtualWindow"
if s.count(a)!=1:raise ValueError(a)
virtual=s[s.index(a):];proof.append("exact GetVirtualWindow sha256="+hashlib.sha256(virtual.encode()).hexdigest());body+=virtual
body=edit(body,"g_application.CurrentFileItem().HasPVRChannelInfoTag()","kodi_touch_route::Playback().pvrChannel",2)
body=edit(body,"CServiceBroker::GetPVRManager()\n              .Get<PVR::GUI::Channels>()\n              .GetChannelNumberInputHandler()\n              .HasChannelNumber()","kodi_touch_route::Playback().channelNumber",2)
body=edit(body,"CServiceBroker::GetPVRManager()\n                   .Get<PVR::GUI::Channels>()\n                   .GetChannelNavigator()\n                   .IsPreview()","kodi_touch_route::Playback().preview",2)
body=edit(body,"      const auto& components = CServiceBroker::GetAppComponents();\n      const auto appPlayer = components.GetComponent<CApplicationPlayer>();\n","",2)
body=edit(body,"appPlayer->IsInMenu()","kodi_touch_route::Playback().menu")
body=edit(body,"appPlayer->GetSeekHandler().HasTimeCode()","kodi_touch_route::Playback().timeCode",2)
notice="".join(s.splitlines(keepends=True)[:8])
window=notice+'#include "input/WindowTranslator.h"\n#include "guilib/WindowIDs.h"\n#include "route.hpp"\n#include <algorithm>\nnamespace {\n'+fallback+'}\n'+body
(out/"window_original.cpp").write_text(window);proof.append("staged window SHA256 "+hashlib.sha256(window.encode()).hexdigest())
s=original["input/InputManager.cpp"]
block=pick(s,"    case XBMC_TOUCH:\n    {","    } // case\n    case XBMC_BUTTON")
a=block.index("\n",block.index("{"))+1;body=block[a:]
body=edit(body,"g_application.OnAction(","dispatch.Immediate(")
body=edit(body,"CServiceBroker::GetGUI()->GetWindowManager().GetActiveWindowOrDialog()","windowId")
body=edit(body,"CServiceBroker::GetAppMessenger()->PostMsg(TMSG_GUI_ACTION, WINDOW_INVALID, -1,\n                                                   static_cast<void*>(action));","dispatch.Post(std::unique_ptr<CAction>(action));")
body=edit(body,"CServiceBroker::GetAppMessenger()->PostMsg(\n              TMSG_GUI_ACTION, WINDOW_INVALID, -1,\n              static_cast<void*>(new CAction(actionId, actionString)));","dispatch.Post(std::make_unique<CAction>(actionId, actionString));")
body=edit(body,"CServiceBroker::GetAppMessenger()->PostMsg(TMSG_GUI_ACTION, WINDOW_INVALID, -1,\n                                                     static_cast<void*>(new CAction(actionId)));","dispatch.Post(std::make_unique<CAction>(actionId));")
body=edit(body,"      break;","      return true;")
route="".join(s.splitlines(keepends=True)[:8])+'#include "route.hpp"\n#include "input/actions/ActionIDs.h"\nnamespace kodi_touch_route {\nbool RouteTouch(const XBMC_Event& newEvent,KODI::KEYMAP::CTouchTranslator* m_touchTranslator,int windowId,Sink& dispatch)\n{\n if(newEvent.type!=XBMC_TOUCH||!m_touchTranslator)return false;\n'+body+'}\n}\n'
(out/"route_original.cpp").write_text(route);proof.append("staged route SHA256 "+hashlib.sha256(route.encode()).hexdigest())
t=edit(original["input/keymaps/touch/TouchTranslator.cpp"],'#include "utils/log.h"','#include "kodi_clog_original.h"')
(out/"TouchTranslator-native.cpp").write_text(t);proof.append("staged keymap SHA256 "+hashlib.sha256(t.encode()).hexdigest())
(out/"keymap-source-proof.txt").write_text("\n".join(proof)+"\n")
