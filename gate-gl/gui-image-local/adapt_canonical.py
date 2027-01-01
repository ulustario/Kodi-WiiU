#!/usr/bin/env python3
"""Una sola copia fisica delle intestazioni che condividono l'ABI del gate GL."""
import hashlib,sys
from pathlib import Path
src,control,touch,graphic,proof=map(Path,sys.argv[1:])
rows=[]
# GUIInfoColor.h del gate GL omette l'include inutilizzato da CGUITexture.
# Ora Update originale usa IsFileItem: rendere esplicito il vero header.
p=control/"GUIInfoColor-original.cpp";raw=p.read_bytes()
want="176f056049a3dffee7a10215ab5dd161fa7c1ff6679ef14b19c422f2701df8af"
if hashlib.sha256(raw).hexdigest()!=want:raise ValueError("Body GUIInfoColor inatteso")
a=b'#include "guilib/guiinfo/GUIInfoColor.h"\n'
if raw.count(a)!=1:raise ValueError("include")
data=raw.replace(a,a+b'#include "guilib/GUIListItem.h"\n');p.write_bytes(data)
rows.append("GUIInfoColor include dependency "+hashlib.sha256(data).hexdigest())
for name in ("windowing/Resolution.h","guilib/GUIMessage.h","input/actions/ActionIDs.h"):
 p=touch/name;raw=p.read_bytes();canonical=graphic/name if name.startswith("windowing/") else src/"xbmc"/name
 if raw!=canonical.read_bytes():raise ValueError("ABI duplicate "+name)
 p.unlink();rows.append("canonical "+name+" "+hashlib.sha256(raw).hexdigest())
proof.write_text("\n".join(rows)+"\n")
