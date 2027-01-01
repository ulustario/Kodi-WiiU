#!/usr/bin/env python3
"""Stage source-first dei messaggi e delle azioni native Kodi."""
import hashlib,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
pins={"guilib/GUIMessage.cpp":"d788434178794697c1542b7a1d99cb136884b76d","guilib/GUIMessage.h":"18e605c81122b6c8ea2b8f5a05888c57fe45762a","input/actions/Action.cpp":"e5ccdd8653064dae5e6c3812f73d1630e5362505","input/actions/Action.h":"9ae8edf69f52c9b0fc1bfc8bbaf9b47cc662b334","input/actions/ActionIDs.h":"ddd0d44cb6078ae0fd722a5e5b36897f76beb4cd","input/actions/ActionTranslator.cpp":"c47ee6b3054ffb6447500620b62fb8075484a63b","input/actions/ActionTranslator.h":"18e4f5769df13c4b8948109df2ffcb0287016ee6","input/keyboard/Key.cpp":"b927b445717b7c30ce0c03a82de440ea5260341a","input/keyboard/Key.h":"588ae6ef4bb084b787e1d9d61995fc7a1d2033c5","input/keyboard/KeyIDs.h":"aceb3318d04ec98b531050d3c55c5ba5a508f241","utils/StringUtils.cpp":"2c77e58ebd70a151a6739fb5227a2bd8d72243cd"}
proof=[];original={}
for path,sha in pins.items():
 data=(src/"xbmc"/path).read_bytes()
 if hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=sha:raise ValueError(path)
 original[path]=data;proof.append("original "+path+" "+hashlib.sha256(data).hexdigest())
def replace(data,a,b):
 a,b=a.encode(),b.encode()
 if data.count(a)!=1:raise ValueError(a)
 return data.replace(a,b)
a=original["input/actions/ActionTranslator.cpp"]
a=replace(a,'#include "interfaces/builtins/Builtins.h"','#include "kodi_clog_original.h"')
a=replace(a,'#include "utils/log.h"\n','')
a=replace(a,"  else if (CBuiltins::GetInstance().HasCommand(strAction))\n    actionId = ACTION_BUILT_IN_FUNCTION;","  // Builtins non disponibile: solo la mappa originale delle azioni native.")
(out/"ActionTranslator-native.cpp").write_bytes(a);proof.append("staged ActionTranslator SHA256 "+hashlib.sha256(a).hexdigest())
g=original["guilib/GUIMessage.cpp"]
g=replace(g,'#include "LocalizeStrings.h"\n','')
g=replace(g,"void CGUIMessage::SetLabel(int iString)\n{\n  m_strLabel = g_localizeStrings.Get(iString);\n}\n","// Il setter di etichetta localizzata resta fuori dal gate.\n")
(out/"GUIMessage-native.cpp").write_bytes(g);proof.append("staged GUIMessage SHA256 "+hashlib.sha256(g).hexdigest())
raw=original["utils/StringUtils.cpp"]
def pick(a,b):
 a,b=a.encode(),b.encode()
 if raw.count(a)!=1 or raw.count(b)!=1:raise ValueError(a)
 v=raw[raw.index(a):raw.index(b)];proof.append("exact "+a.decode()+" sha256="+hashlib.sha256(v).hexdigest());return v
lower=pick("[[nodiscard]] constexpr char ToLowerAscii","/*!\n * Locale unaware version of toupper")
transform=pick("template<typename Str, typename Fn>\nvoid transformString","std::string StringUtils::ToUpper(const std::string& str)")
method=pick("void StringUtils::ToLower(std::string &str)","void StringUtils::ToLower(std::wstring &str)")
(out/"action-string-utils.cpp").write_bytes(b"".join(raw.splitlines(keepends=True)[:8])+b'#include "utils/StringUtils.h"\n#include <algorithm>\nnamespace {\n'+lower+b'}\n'+transform+method)
(out/"input-source-proof.txt").write_text("\n".join(proof)+"\n")
