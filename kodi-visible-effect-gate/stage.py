#!/usr/bin/env python3
"""Stage rigorosamente originale dei metodi programmatici VisibleEffect."""
import hashlib,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
pins={"guilib/VisibleEffect.cpp":"ef953a9537ebfc63823f16f07a7e5e2699b96cc9","guilib/VisibleEffect.h":"1cc4a092ccd2423ae5ae8801875967635c49fd0e","guilib/Tween.h":"6aea30238e776ce0dc59b65d34d6003c1a67e4a8","interfaces/info/InfoBool.h":"a4bf0b4a84fe3d826e1f88a20bef0c77e1928b42","utils/ColorUtils.cpp":"dd8e4c03f24c4d6b1d4713660003ff7d1d44113a","utils/ColorUtils.h":"79c92e2db4b1b287041ad4f5e78e00806b1b4623","utils/TransformMatrix.h":"a9bf8fdc743312ae4c5582240bc7cc7bcb0ff4eb","utils/Geometry.h":"ba79b851e46634ee65cc6243443ac5fefcc3c2a1","utils/Map.h":"17af54548f6d028dc168eeb8b3c8076af278f5cd"}
proof=[];original={}
for path,sha in pins.items():
 data=(src/"xbmc"/path).read_bytes()
 if hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()!=sha:raise ValueError(path)
 original[path]=data;proof.append("original "+path+" "+hashlib.sha256(data).hexdigest())
raw=original["guilib/VisibleEffect.cpp"]
def pick(a,b):
 a,b=a.encode(),b.encode()
 if raw.count(a)!=1 or raw.count(b)!=1:raise ValueError(a)
 v=raw[raw.index(a):raw.index(b)]
 proof.append("exact "+a.decode()+" sha256="+hashlib.sha256(v).hexdigest())
 return v
body=pick("CAnimEffect::CAnimEffect(unsigned int delay","std::shared_ptr<Tweener> CAnimEffect::GetTweener")+pick("CFadeEffect::CFadeEffect(float start","CSlideEffect::CSlideEffect(const TiXmlElement")+pick("void CSlideEffect::ApplyEffect","CRotateEffect::CRotateEffect(const TiXmlElement")+pick("void CRotateEffect::ApplyEffect","CZoomEffect::CZoomEffect(const TiXmlElement")+pick("void CZoomEffect::ApplyEffect","CAnimation::CAnimation()")+pick("CAnimation::CAnimation()","bool CAnimation::CheckCondition()")
a=b"CScroller::CScroller(unsigned int duration"
if raw.count(a)!=1:raise ValueError(a)
scroll=raw[raw.index(a):];proof.append("exact CScroller methods sha256="+hashlib.sha256(scroll).hexdigest());body+=scroll
# Il copy operator originale richiede le vtable degli effetti geometrici. Questo
# gate non crea effetti rotazione XML: la chiamata dipendente viewport fallisce
# esplicitamente, non inventiamo un rapporto o un servizio grafico.
a=b"CServiceBroker::GetWinSystem()->GetGfxContext().GetScalingPixelRatio()"
if body.count(a)!=1:raise ValueError(a)
body=body.replace(a,b"kodi_programmatic_pixel_ratio()")
notice=b"".join(raw.splitlines(keepends=True)[:8])
staged=notice+b'#include "VisibleEffect.h"\n#include "Tween.h"\n#include <cassert>\n#include <utility>\nfloat kodi_programmatic_pixel_ratio();\n'+body
(out/"visible_original.cpp").write_bytes(staged);proof.append("staged visible SHA256 "+hashlib.sha256(staged).hexdigest())
c=original["utils/ColorUtils.cpp"];a=b"ColorFloats UTILS::COLOR::ConvertToFloats";b=b"std::string UTILS::COLOR::ConvertToHexRGB"
if c.count(a)!=1 or c.count(b)!=1:raise ValueError(a)
chosen=c[c.index(a):c.index(b)];proof.append("exact ConvertToFloats sha256="+hashlib.sha256(chosen).hexdigest())
(out/"color_original.cpp").write_bytes(b"".join(c.splitlines(keepends=True)[:8])+b'#include "utils/ColorUtils.h"\nusing namespace UTILS::COLOR;\n'+chosen)
(out/"visible-source-proof.txt").write_text("\n".join(proof)+"\n")
