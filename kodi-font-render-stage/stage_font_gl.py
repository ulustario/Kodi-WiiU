#!/usr/bin/env python3
"""Stage exact Kodi GUIFontTTFGL; initial real software-clipped R8 route only."""
import hashlib,subprocess,sys
from pathlib import Path
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
 "xbmc/guilib/GUIFontTTFGL.cpp":"12889c9b1dad154bf2e3d3d4861c1a1676bfeaa8",
 "xbmc/guilib/GUIFontTTFGL.h":"22fbe6419b81c13d1cac0d9172573805af7949f2",
 "system/shaders/GL/1.5/gl_shader_frag_fonts.glsl":"1de6ddcc689e87b219ada0409899d8a77eb3f502",
 "system/shaders/GL/1.5/gl_shader_vert.glsl":"a8568310c2b88b9bc033990308998f2a612ef2fa",
}
def edit(s,a,b,n=1):
 if s.count(a)!=n:raise ValueError("Unexpected upstream anchor: "+a[:80])
 return s.replace(a,b)
def adapt(path,s):
 if path!="xbmc/guilib/GUIFontTTFGL.cpp":return s
 s=edit(s,'#include "GUIFontTTFGL.h"\n\n#include "GUIFont.h"\n#include "GUIFontManager.h"\n#include "ServiceBroker.h"\n#include "Texture.h"\n#include "TextureManager.h"\n#include "gui3d.h"\n#include "rendering/MatrixGL.h"\n#include "rendering/gl/RenderSystemGL.h"\n#include "utils/GLUtils.h"\n#include "utils/log.h"\n#include "windowing/GraphicContext.h"',
 '#include "GUIFontTTFGL.h"\n\n#include "GUIFont.h"\n#pragma pack(push)\n#include "Texture.h"\n#pragma pack(pop)\n#include "font_gl_platform.hpp"\n#include "texture_platform.hpp"\n#include "utils/log.h"\n#include <algorithm>\n#include <cstdlib>\n#include <cstring>')
 s=edit(s,'  CRenderSystemGL* renderSystem = dynamic_cast<CRenderSystemGL*>(CServiceBroker::GetRenderSystem());\n  renderSystem->GetRenderVersion(major, minor);',
 '''  // Limite del gate: solo atlas A8 contiguo, dimensioni coerenti e GL core.
  if (!m_texture || !m_texture->GetPixels() ||
      !m_texture->GetWidth() || !m_texture->GetHeight() ||
      m_texture->GetWidth() != m_texture->GetTextureWidth() ||
      m_texture->GetHeight() != m_texture->GetTextureHeight() ||
      m_texture->GetPitch() != m_texture->GetWidth() ||
      m_texture->GetWidth() % 4 != 0 ||
      m_texture->GetRows() != m_texture->GetHeight() ||
      m_updateY1 > m_updateY2 || m_updateY2 > m_texture->GetHeight())
    return kodi_font_platform::RejectAtlas();
  kodi_texture_platform::GetRenderVersion(major, minor);
  if (major < 3)
    return kodi_font_platform::RejectAtlas();''')
 s=edit(s,'  renderSystem->EnableShader(ShaderMethodGL::SM_FONTS);','  if (!kodi_font_platform::EnableShader())\n    return false;')
 s=edit(s,'CServiceBroker::GetGUI()->GetTextureManager().ReleaseHwTexture','kodi_texture_platform::ReleaseHwTexture',2)
 s=edit(s,'VerifyGLState();','kodi_font_platform::VerifyGLState();',1)
 s=edit(s,'''  CWinSystemBase* const winSystem = CServiceBroker::GetWinSystem();
  if (!winSystem)
    return;

  CRenderSystemGL* renderSystem = dynamic_cast<CRenderSystemGL*>(CServiceBroker::GetRenderSystem());

  GLint posLoc = renderSystem->ShaderGetPos();
  GLint colLoc = renderSystem->ShaderGetCol();
  GLint tex0Loc = renderSystem->ShaderGetCoord0();
  GLint modelLoc = renderSystem->ShaderGetModel();''',
 '''  // GetCharacter may End() before the first atlas is allocated.  No
  // shader or geometry exists in that empty phase; do not fabricate a draw.
  if (!kodi_font_platform::IsDrawing() && m_vertex.empty() && m_vertexTrans.empty())
    return;
  // This gate has the original software-clipped vertex path only.
  if (!kodi_font_platform::IsDrawing() || !m_vertexTrans.empty() ||
      m_vertex.size() % 4 != 0 || m_vertex.size() > 4096)
    std::abort();

  GLint posLoc = kodi_font_platform::ShaderGetPos();
  GLint colLoc = kodi_font_platform::ShaderGetCol();
  GLint tex0Loc = kodi_font_platform::ShaderGetCoord0();''')
 start=s.index('  if (!m_vertexTrans.empty())\n')
 end=s.index('  // Disable the attributes used by this shader',start)
 s=s[:start]+'''  // Hardware-clipped translated vertices are rejected above; their original
  // window/render-system dependencies are not replaced with fake services.

'''+s[end:]
 s=edit(s,'  renderSystem->DisableShader();','  kodi_font_platform::DisableShader();')
 s=edit(s,'''  newHeight = CTexture::PadPow2(newHeight);
''','''  // Bound this diagnostic atlas, not the general Kodi hardware limit.
  if (!newHeight || newHeight > kodi_texture_platform::GetMaxTextureSize())
  {
    kodi_font_platform::RejectAtlas();
    return nullptr;
  }
  newHeight = CTexture::PadPow2(newHeight);
  if (!newHeight || !m_textureWidth ||
      static_cast<uint64_t>(m_textureWidth) * newHeight > 4ull * 1024 * 1024)
  {
    kodi_font_platform::RejectAtlas();
    return nullptr;
  }
''')
 s=edit(s,'''  m_textureHeight = newTexture->GetHeight();
''','''  if (newTexture->GetWidth() != m_textureWidth ||
      newTexture->GetHeight() != newHeight ||
      newTexture->GetPitch() != newTexture->GetWidth() ||
      newTexture->GetRows() != newTexture->GetHeight() ||
      (m_texture && (m_texture->GetPitch() != newTexture->GetPitch() ||
                     m_texture->GetHeight() > newTexture->GetHeight())))
  {
    kodi_font_platform::RejectAtlas();
    return nullptr;
  }

  m_textureHeight = newTexture->GetHeight();
''')
 s=edit(s,'''  FT_Bitmap bitmap = bitGlyph->bitmap;

  unsigned char* source = bitmap.buffer;''','''  if (!bitGlyph || !m_texture || !m_texture->GetPixels())
    return kodi_font_platform::RejectAtlas();
  FT_Bitmap bitmap = bitGlyph->bitmap;
  // Original copy advances by bitmap.width; only the real tested contiguous
  // 8-bit FreeType grayscale bitmap representation is accepted here.
  if (!bitmap.buffer || bitmap.pixel_mode != FT_PIXEL_MODE_GRAY ||
      bitmap.num_grays != 256 || bitmap.pitch <= 0 ||
      static_cast<unsigned int>(bitmap.pitch) != bitmap.width ||
      x1 >= x2 || y1 >= y2 || x2 > m_texture->GetWidth() ||
      y2 > m_texture->GetHeight() || x2 - x1 > bitmap.width ||
      y2 - y1 > bitmap.rows || m_texture->GetPitch() != m_texture->GetWidth())
    return kodi_font_platform::RejectAtlas();

  unsigned char* source = bitmap.buffer;''')
 if "CServiceBroker" in s or "renderSystem->" in s or "CWinSystemBase" in s:raise ValueError("Unresolved service in selected source")
 return s
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def stage(kodi,destination):
 root=kodi.resolve()
 if subprocess.check_output(["git","-c","safe.directory="+str(root),"-C",str(root),"rev-parse","HEAD"],text=True).strip()!=PIN:raise ValueError("Pin Kodi inatteso")
 destination.mkdir(parents=True,exist_ok=True)
 proof=[]
 for path,want in BLOBS.items():
  raw=(root/path).read_bytes()
  if blob(raw)!=want:raise ValueError("Source mismatch "+path)
  data=adapt(path,raw.decode()).encode()
  relative=path.removeprefix("xbmc/").removeprefix("system/shaders/GL/1.5/")
  target=destination/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
  proof.append(f"{want} {hashlib.sha256(raw).hexdigest()} {hashlib.sha256(data).hexdigest()} {path}")
 (destination/"font-gl-source-proof.txt").write_text("\n".join(proof)+"\n")
 print("KODI_FONT_GL_SOURCE_STAGE_PASS (R8 software-clipped path only)")
if __name__=="__main__":
 if len(sys.argv)!=3:raise SystemExit("Uso: stage_font_gl.py KODI OUT")
 stage(Path(sys.argv[1]),Path(sys.argv[2]))
