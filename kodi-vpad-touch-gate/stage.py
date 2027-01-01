#!/usr/bin/env python3
"""Stage source-first del recognizer touch Kodi e dei detector originali."""
from pathlib import Path
import hashlib,sys
source,out=map(Path,sys.argv[1:]);src=source/"xbmc"
pins={'guilib/GUIMessage.h': '18e605c81122b6c8ea2b8f5a05888c57fe45762a', 'input/actions/ActionIDs.h': 'ddd0d44cb6078ae0fd722a5e5b36897f76beb4cd', 'input/keyboard/XBMC_keyboard.h': 'a450dbcf7a8ac8a285039942654ffcf82a6c913e', 'input/keyboard/XBMC_keysym.h': 'c4fdf21524518bd1f5849cb478b1df9a63f57a1f', 'input/touch/ITouchActionHandler.h': 'ec265e3bebbd63e99a5b2c5451acd4dcf1ec77f5', 'input/touch/ITouchInputHandler.h': 'e8a235cf3904b1dc13b6ceb50a17e035866c2540', 'input/touch/ITouchInputHandling.cpp': '6a47f44d7edb4c189c3cf4635482d2834c6efd75', 'input/touch/ITouchInputHandling.h': '33a9f4b87bfc5ae1e4669143a0d17fd19458c240', 'input/touch/TouchTypes.h': '06d7cf7fac25d117dc0ad23d8d9f99c4be90c1ff', 'input/touch/generic/GenericTouchActionHandler.cpp': '265f2a1f20890ec69d0c199b893c9870b7f5cc55', 'input/touch/generic/GenericTouchActionHandler.h': '5cdd4043f5df7188ff61d90c7c19b672e16117c6', 'input/touch/generic/GenericTouchInputHandler.cpp': '3b863d30cbcf55fd17c816da49a59f963ddcd9ae', 'input/touch/generic/GenericTouchInputHandler.h': '7b9a800a524ff1f0af5e69cc9c7372b9ba3241f4', 'input/touch/generic/GenericTouchPinchDetector.cpp': '00c3885dd5f28960bda90f122bcc5db639f02fac', 'input/touch/generic/GenericTouchPinchDetector.h': '86931e3e7174db974384127f774f98d55a98cc8d', 'input/touch/generic/GenericTouchRotateDetector.cpp': 'c7594b4d757acddbe3b6d6139ed1f48077a1288e', 'input/touch/generic/GenericTouchRotateDetector.h': '7db26f7fde2533163cd9f995175b0705e7c27d18', 'input/touch/generic/GenericTouchSwipeDetector.cpp': '749eb0b2444bb91a16ec4e16691c84ffab417d61', 'input/touch/generic/GenericTouchSwipeDetector.h': 'bd6f5da22bbf4cb1fbfab00b24b996810146131b', 'input/touch/generic/IGenericTouchGestureDetector.h': 'c47d8c8b163e32e272500d9a440d29b033e9b679', 'utils/Vector.cpp': '1f3a2fdfc8bd3c6928d5d749e8e2d1ec34635fde', 'utils/Vector.h': 'f427ec934ce2a05ddac4446197e0f65e721650d5', 'windowing/Resolution.h': '0edf0ffe81b8ff6eb577f603fe79ef1f52b223a7', 'windowing/XBMC_events.h': '70a1999093801d141a9a26865ffd5fe81ae8588e'}
proof=[]
for path,sha in pins.items():
 raw=(src/path).read_bytes()
 if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=sha:raise ValueError(path)
 proof.append("original "+path+" "+hashlib.sha256(raw).hexdigest())
 p=out/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
g=out/"input/touch/generic"
def edit(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError(a)
 return s.replace(a,b)
p=g/"GenericTouchInputHandler.h";s=p.read_text()
s=edit(s,'#include "threads/Timer.h"','#include <cstdint>')
s=edit(s,'class CGenericTouchInputHandler : public ITouchInputHandler, private ITimerCallback','class CGenericTouchInputHandler : public ITouchInputHandler')
s=edit(s,'  static constexpr int MAX_POINTERS = 2;','  static constexpr int MAX_POINTERS = 2;\n  void AdvanceHold(int64_t time);')
s=edit(s,'  // implementation of ITimerCallback\n  void OnTimeout() override;','  // Deadline esplicita del poll Wii U; nessun thread timer fittizio.\n  void OnTimeout();\n  void ArmHold(int64_t time);\n  void CancelHold() { m_holdDeadline=-1; }')
s=edit(s,'  std::unique_ptr<CTimer> m_holdTimer;','  int64_t m_holdDeadline=-1;')
p.write_text(s)
p=g/"GenericTouchInputHandler.cpp";s=p.read_text()
s=edit(s,'#include "utils/log.h"','#include "kodi_clog_original.h"\n#include <limits>\n#include <chrono>')
s=edit(s,'CGenericTouchInputHandler::CGenericTouchInputHandler() : m_holdTimer(new CTimer(this))\n{\n}','CGenericTouchInputHandler::CGenericTouchInputHandler() = default;')
s=edit(s,'m_holdTimer->Start(TOUCH_HOLD_TIMEOUT);','ArmHold(time);',2)
s=edit(s,'m_holdTimer->Stop(true);','CancelHold();')
s=edit(s,'m_holdTimer->Stop(false);','CancelHold();')
s=edit(s,'m_holdTimer->Stop();','CancelHold();')
s=edit(s,'case TouchInputAbort:\n    {\n      triggerDetectors(event, pointer);','case TouchInputAbort:\n    {\n      CancelHold();\n      triggerDetectors(event, pointer);')
s=edit(s,'void CGenericTouchInputHandler::OnTimeout()','''void CGenericTouchInputHandler::ArmHold(int64_t time)
{
  const auto duration=std::chrono::duration_cast<std::chrono::nanoseconds>(TOUCH_HOLD_TIMEOUT).count();
  m_holdDeadline=time<=std::numeric_limits<int64_t>::max()-duration ? time+duration : -1;
}

void CGenericTouchInputHandler::AdvanceHold(int64_t time)
{
  std::unique_lock<CCriticalSection> lock(m_critical);
  if (m_holdDeadline>=0 && time>=m_holdDeadline)
  {
    CancelHold();
    OnTimeout();
  }
}

void CGenericTouchInputHandler::OnTimeout()''')
p.write_text(s)
p=g/"GenericTouchActionHandler.cpp";s=p.read_text()
s=edit(s,'#include "ServiceBroker.h"\n#include "application/AppInboundProtocol.h"\n#include "guilib/GUIComponent.h"\n#include "guilib/GUIWindowManager.h"','#include "touch_dispatch.hpp"\n#include "guilib/GUIMessage.h"')
s=edit(s,'using namespace KODI::MESSAGING;','')
s=edit(s,'CServiceBroker::GetGUI()->GetWindowManager().SendMessage(msg)','kodi_touch_dispatch::Query(msg)')
s=edit(s,'  std::shared_ptr<CAppInboundProtocol> appPort = CServiceBroker::GetAppPort();\n  if (appPort)\n    appPort->OnEvent(newEvent);','  kodi_touch_dispatch::Emit(newEvent);',2)
p.write_text(s)

for path in pins:
 p=out/path
 proof.append("staged "+path+" "+hashlib.sha256(p.read_bytes()).hexdigest())
(out/"touch-source-proof.txt").write_text("\n".join(proof)+"\n")
