#!/usr/bin/env python3
"""Proiezione CPU dei soli metodi originali timing animazione, non ABI CGUITexture."""
import hashlib,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:]);raw=(src/"xbmc/guilib/GUITexture.cpp").read_bytes()
assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="7f2f51dbbc694aff25a1d1648301a28411b558e2"
a,b=b"bool CGUITexture::UpdateAnimFrame(",b"bool CGUITexture::SetVisible("
c,d=b"void CGUITexture::ResetAnimState()",b"bool CGUITexture::SetWidth("
for key in (a,b,c,d):assert raw.count(key)==1
timing=raw[raw.index(a):raw.index(b)];reset=raw[raw.index(c):raw.index(d)]
out.mkdir(parents=True,exist_ok=True)
(out/"animation_original.cpp").write_bytes(b"".join(raw.splitlines(keepends=True)[:8])+b'#include "animation_projection.hpp"\n'+timing+reset)
(out/"proof.txt").write_text("original UpdateAnimFrame "+hashlib.sha256(timing).hexdigest()+"\noriginal ResetAnimState "+hashlib.sha256(reset).hexdigest()+"\n")
