#!/usr/bin/env python3
"""Stage actual CGUIFontTTF / cache plus narrow local diagnostic boundaries."""
import hashlib,subprocess,sys
from pathlib import Path
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
 "xbmc/guilib/GUIFontTTF.cpp":"e7bd08c7a9fafbc1474e040f7ae6f880cd567c58",
 "xbmc/guilib/GUIFontTTF.h":"2ed270343d4715e48583caf258dead47b5f7111b",
 "xbmc/guilib/GUIFontCache.cpp":"70f17acc391215a48301b387db34e74901d657fa",
 "xbmc/guilib/GUIFontCache.h":"8a967fa4a28980eb102e91ec515ab815e544d66c",
 "xbmc/guilib/GUIFont.h":"c14f8775ea2d1e9276d81c2818c1c09701dc91eb",
 "xbmc/utils/MathUtils.h":"2b1dbcc51fc6b0cf5df6c2294612a8007c3ec4b0",
}
def edit(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError("Unexpected original anchor: "+a[:80])
 return s.replace(a,b)
def adapt(path,s):
 if path.endswith("MathUtils.h"):
  # Same tested portable guard of gate-gl/original_gui_batch.py.
  return edit(s,"#if defined(__aarch64__) ||","#if defined(__WIIU__) || defined(__aarch64__) ||")
 if not path.endswith("GUIFontTTF.cpp"):return s
 s=edit(s,'''#include "GUIFontManager.h"
#include "ServiceBroker.h"
#include "Texture.h"
#include "URL.h"
#include "filesystem/File.h"
#include "filesystem/SpecialProtocol.h"
#include "rendering/RenderSystem.h"
#include "threads/SystemClock.h"
#include "utils/MathUtils.h"
#include "utils/log.h"
#include "windowing/GraphicContext.h"
#include "windowing/WinSystem.h"''','''#pragma pack(push)
#include "guilib/Texture.h"
#pragma pack(pop)
#include "font_base_platform.hpp"
#include "texture_platform.hpp"
#include "utils/MathUtils.h"
#include "kodi_clog_original.h"
#include "windowing/GraphicContext.h"
#include <algorithm>
#include <cstdlib>''')
 start=s.index('    CURL realFile(CSpecialProtocol::TranslatePath(filename));')
 end=s.index('    unsigned int ydpi = 72;',start)
 old=s[start:end]
 if 'FT_New_Memory_Face(m_library, reinterpret_cast<const FT_Byte*>(memoryBuf.data()),' not in old:raise ValueError("Missing real memory-face route")
 s=s[:start]+'''    // Explicit local content file only; keep original FreeType memory-face
    // path, with the original member buffer retaining bytes for face lifetime.
    memoryBuf.clear();
    if (!kodi_font_base_platform::ReadFont(filename, memoryBuf))
      return nullptr;
    if (FT_New_Memory_Face(m_library, reinterpret_cast<const FT_Byte*>(memoryBuf.data()),
                           memoryBuf.size(), 0, &face) != 0)
      return nullptr;

'''+s[end:]
 s=edit(s,'''XBMC_GLOBAL_REF(CFreeTypeLibrary, g_freeTypeLibrary); // our freetype library
#define g_freeTypeLibrary XBMC_GLOBAL_USE(CFreeTypeLibrary)''','''// Actual original CFreeTypeLibrary object, scoped to this diagnostic process.
static CFreeTypeLibrary g_freeTypeLibrary;''')
 s=edit(s,'m_renderSystem(CServiceBroker::GetRenderSystem())','m_renderSystem(nullptr) // no fabricated render service')
 s=edit(s,'    g_fontManager.FreeFontFile(this);','    std::abort(); // manager path unavailable: gate uses explicit RAII ownership')
 s=edit(s,'m_renderSystem->GetMaxTextureSize()','kodi_texture_platform::GetMaxTextureSize()',4)
 s=edit(s,'const bool hardwareClipping = m_renderSystem->ScissorsCanEffectClipping();','constexpr bool hardwareClipping = false; // selected software-clipped profile')
 s=edit(s,'  if (!m_renderSystem->ScissorsCanEffectClipping())\n    context.ClipRect(vertex, texture);','  context.ClipRect(vertex, texture); // actual software clipping')
 if any(x in s for x in ("CServiceBroker::","m_renderSystem->","g_fontManager","CSpecialProtocol::","XFILE::CFile")):raise ValueError("Unsupported remaining service")
 return s
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def stage(kodi,destination):
 root=kodi.resolve()
 if subprocess.check_output(["git","-c","safe.directory="+str(root),"-C",str(root),"rev-parse","HEAD"],text=True).strip()!=PIN:raise ValueError("Wrong Kodi pin")
 destination.mkdir(parents=True,exist_ok=True)
 proof=[]
 for path,want in BLOBS.items():
  raw=(root/path).read_bytes()
  if blob(raw)!=want:raise ValueError("Wrong source "+path)
  data=adapt(path,raw.decode()).encode()
  relative=path.removeprefix("xbmc/")
  target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
  proof.append(f"{want} {hashlib.sha256(raw).hexdigest()} {hashlib.sha256(data).hexdigest()} {path}")
 # The already merged original renderer stage uses full log/Texture include
 # names. Select the previously verified canonical logging declaration and
 # same real texture header, without modifying original methods again.
 path=destination/"guilib/GUIFontTTFGL.cpp"
 raw=path.read_bytes()
 if hashlib.sha256(raw).hexdigest()!="2791daa3f5d1a7682c7b6870389ba88453bd6e1b059b9bd59712790e666e4068":raise ValueError("Wrong previous renderer stage")
 data=edit(edit(raw.decode(),'#include "utils/log.h"','#include "kodi_clog_original.h"'),'#include "Texture.h"','#include "guilib/Texture.h"').encode()
 path.write_bytes(data);proof.append(f"{hashlib.sha256(raw).hexdigest()} {hashlib.sha256(data).hexdigest()} renderer-include-boundary")
 (destination/"font-base-source-proof.txt").write_text("\n".join(proof)+"\n")
 print("KODI_FONT_BASE_SOURCE_STAGE_PASS")
if __name__=="__main__":
 if len(sys.argv)!=3:raise SystemExit("Usage: stage_base.py KODI OUT")
 stage(Path(sys.argv[1]),Path(sys.argv[2]))
