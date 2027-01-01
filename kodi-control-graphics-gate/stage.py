#!/usr/bin/env python3
"""Stage GenerateAABB/GetFPS e Project reali per il controllo immagine."""
import hashlib,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
pins={"windowing/GraphicContext.cpp":"e3300e925c5390e317bca9151c30551a3530379b","rendering/gl/RenderSystemGL.cpp":"91dfc4496a8320d5978ff38df4bda80589329b34","rendering/MatrixGL.cpp":"6e903831de11a1ce27c91fbf84b5390888535d19","rendering/MatrixGL.h":"333da2f8eff2ed5aae6d947577e564d05d810393"}
proof=[];original={}
for path,sha in pins.items():
 raw=(src/"xbmc"/path).read_bytes()
 if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=sha:raise ValueError(path)
 original[path]=raw.decode();proof.append("original "+path+" "+hashlib.sha256(raw).hexdigest())
def pick(s,a,b):
 if s.count(a)!=1 or s.count(b)!=1:raise ValueError(a)
 v=s[s.index(a):s.index(b)];proof.append("exact "+a+" "+hashlib.sha256(v.encode()).hexdigest());return v
def edit(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError((a,n,s.count(a)))
 return s.replace(a,b)
def emit(p,s):
 (out/p).write_text(s);proof.append("staged "+p+" "+hashlib.sha256(s.encode()).hexdigest())
g=original["windowing/GraphicContext.cpp"]
aabb=pick(g,"CRect CGraphicContext::GenerateAABB","// NOTE: This routine is currently called")
aabb=edit(aabb,"CServiceBroker::GetRenderSystem()->Project(","kodi_control_graphics::Project(",4)
fps=pick(g,"float CGraphicContext::GetFPS() const","float CGraphicContext::GetDisplayLatency() const")
fps=edit(fps,"GetResInfo()","kodi_control_graphics::Resolution(*this)")
emit("control-graphic-context-original.cpp","".join(g.splitlines(keepends=True)[:8])+'#include "control_graphics.hpp"\n'+aabb+fps)
r=original["rendering/gl/RenderSystemGL.cpp"]
p=pick(r,"void CRenderSystemGL::Project(float &x","void CRenderSystemGL::CalculateMaxTexturesize()")
p=edit(p,"void CRenderSystemGL::Project(float &x, float &y, float &z)","void kodi_control_graphics::Project(float &x, float &y, float &z)")
p=edit(p,"  GLfloat coordX, coordY, coordZ;","  const auto viewport=Viewport();\n  GLfloat coordX, coordY, coordZ;")
p=edit(p,"m_viewPort","viewport.data()",3)
emit("control-project-original.cpp","".join(r.splitlines(keepends=True)[:8])+'#include "control_graphics.hpp"\n#include "rendering/MatrixGL.h"\n'+p)
(out/"control-graphics-source-proof.txt").write_text("\n".join(proof)+"\n")
