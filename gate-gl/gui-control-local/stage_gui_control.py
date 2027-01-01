#!/usr/bin/env python3
"""Stage source-first dei metodi originali CGUITexture di allocazione locale e animazione."""
import hashlib,sys
from pathlib import Path
src,out,proof=map(Path,sys.argv[1:]);raw=(src/"xbmc/guilib/GUITexture.cpp").read_bytes()
if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!="7f2f51dbbc694aff25a1d1648301a28411b558e2":raise ValueError("GUITexture.cpp")
rows=[]
def pick(a,b):
 a=a.encode();b=b.encode()
 if raw.count(a)!=1 or raw.count(b)!=1:raise ValueError(a)
 v=raw[raw.index(a):raw.index(b)]
 rows.append("original "+a.decode()+" sha256="+hashlib.sha256(v).hexdigest())
 return v
def edit(data,old,new,count=1):
 a,b=old.encode(),new.encode()
 if data.count(a)!=count:raise ValueError(a)
 return data.replace(a,b)
process=pick("bool CGUITexture::AllocateOnDemand()","void CGUITexture::Render()")
alloc=pick("bool CGUITexture::AllocResources()","bool CGUITexture::CalculateSize()")
# Conservarsi il tentativo originale bundle-only; il loader grandi immagini
# non è disponibile in questo gate e fallisce esplicitamente.
a=alloc.index(b"    if (m_isAllocated != NORMAL)");b=alloc.index(b"  else if (!IsAllocated())",a)
alloc=alloc[:a]+b"""    if (m_isAllocated != NORMAL)
    {
      m_isAllocated = LARGE_FAILED;
      return false;
    }
  }
"""+alloc[b:]
alloc=edit(alloc,"CServiceBroker::GetGUI()->GetTextureManager()","kodi_gui_local_control::Manager()",4)
free=pick("void CGUITexture::FreeResources(","bool CGUITexture::SetVisible(")
free=edit(free,"  if (m_isAllocated == LARGE || m_isAllocated == LARGE_FAILED)\n    CServiceBroker::GetGUI()->GetLargeTextureManager().ReleaseImage(m_info.filename, immediately || (m_isAllocated == LARGE_FAILED));","  // LARGE_FAILED non possiede risorse nel gate locale. LARGE non è raggiungibile.\n  if (m_isAllocated == LARGE)\n    std::abort();")
free=edit(free,"CServiceBroker::GetGUI()->GetTextureManager()","kodi_gui_local_control::Manager()",2)
filename=pick("bool CGUITexture::SetFileName(","int CGUITexture::GetOrientation()")
notice=b"".join(raw.splitlines(keepends=True)[:8])
body=notice+b'''#include "guilib/GUITexture.h"
#include "gui_local_control.hpp"
#include "utils/StringUtils.h"
#include <cstdlib>
'''+process+alloc+free+filename
p=out/"guilib/GUITexture-local-control.cpp";p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(body)
rows.append("stage SHA256 "+hashlib.sha256(body).hexdigest())
proof.write_text("\n".join(rows)+"\n")
print("KODI_GUI_CONTROL_LOCAL_SOURCE_STAGE_PASS")
