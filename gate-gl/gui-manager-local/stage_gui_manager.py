#!/usr/bin/env python3
"""Proiezione source-first di CGUITextureManager locale, senza file/skin/VFS fittizi."""
from pathlib import Path
import hashlib,sys
def main(src,out,texture,proof):
 raw=(src/"xbmc/guilib/TextureManager.cpp").read_bytes()
 hdr=(src/"xbmc/guilib/TextureManager.h").read_bytes()
 if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!="ae002d0f3544106518fdcc60330745131bd7c35d":raise ValueError("TextureManager.cpp")
 if hashlib.sha1(b"blob "+str(len(hdr)).encode()+b"\0"+hdr).hexdigest()!="ef3128e360f41fc2c82d25fbd2c7c72487ea1901":raise ValueError("TextureManager.h")
 def edit(b,a,v,count=1):
  a=a.encode();v=v.encode()
  if b.count(a)!=count:raise ValueError(a)
  return b.replace(a,v)
 rows=[]
 def pick(a,b):
  a=a.encode();b=b.encode()
  if raw.count(a)!=1 or raw.count(b)!=1:raise ValueError(a)
  v=raw[raw.index(a):raw.index(b)]
  rows.append("original "+a.decode()+" sha256="+hashlib.sha256(v).hexdigest())
  return v
 hdr=edit(hdr,'#include "GUIComponent.h"\n','// Include del client non richiesto dal gate locale.\n')
 hdr=edit(hdr,'#include "TextureBundle.h"','#pragma pack(push)\n#include "guilib/TextureBundle.h"\n#pragma pack(pop)')
 hdr=edit(hdr,'  bool HasTexture(', '  bool OpenLocalBundle(const std::string& path);\n  bool HasTexture(')
 ctor=pick("CGUITextureManager::CGUITextureManager(void)","bool CGUITextureManager::CanLoad(")
 has=pick("bool CGUITextureManager::CanLoad(","const CTextureArray& CGUITextureManager::Load(")
 has=edit(has,"  if (!CURL::IsFullPath(texturePath))\n    return true;  // assume we have it\n\n  // we can't (or shouldn't) be loading from remote paths, so check these\n  return URIUtils::IsHD(texturePath);","  return texturePath.front() != '/' && texturePath.front() != '\\\\' &&\n         texturePath.find(':') == std::string::npos && texturePath.find('\\0') == std::string::npos;")
 has=edit(has,"  std::string fullPath = GetTexturePath(textureName);\n  if (path)\n    *path = fullPath;\n\n  return !fullPath.empty();","  // Nessuna risoluzione di file sciolti o VFS in questo gate.\n  return false;")
 load=pick("const CTextureArray& CGUITextureManager::Load(","void CGUITextureManager::ReleaseTexture(")
 # I due rami bundle originali sono mantenuti; il ramo animazione da file
 # e texture sciolta richiedono VFS e decoder esterni non ancora integrati.
 a=load.index(b"  else if (StringUtils::EndsWithNoCase(strPath");b=load.index(b"  std::unique_ptr<CTexture> pTexture;",a)
 load=load[:a]+load[b:]
 load=edit(load,"  else\n  {\n    pTexture = CTexture::LoadFromFile(strPath);\n    if (!pTexture)\n      return emptyTexture;\n    width = pTexture->GetWidth();\n    height = pTexture->GetHeight();\n  }","  else\n    return emptyTexture; // confine locale bundle-only")
 release=pick("void CGUITextureManager::ReleaseTexture(","void CGUITextureManager::Dump()")
 flush=pick("void CGUITextureManager::Flush()","void CGUITextureManager::SetTexturePath(")
 a=b"std::vector<std::string> CGUITextureManager::GetBundledTexturesFromPath("
 if raw.count(a)!=1:raise ValueError("listing")
 listing=raw[raw.index(a):]
 rows.append("original GetBundledTexturesFromPath sha256="+hashlib.sha256(listing).hexdigest())
 native=ctor+has+load+release+flush+listing
 native=edit(native,"CServiceBroker::GetWinSystem()->GetGfxContext()","kodi_texture_platform::Context()",6)
 native+=b"""\n// Esplicita apertura del solo bundle locale base; niente cambio dietro cache viva.
bool CGUITextureManager::OpenLocalBundle(const std::string& path)
{
  std::unique_lock<CCriticalSection> lock(m_section);
  if (!m_vecTextures.empty() || !m_unusedTextures.empty())
    return false;
  return m_TexBundle[1].OpenLocalBundle(path);
}
"""
 notice=b"".join(raw.splitlines(keepends=True)[:8])
 native=notice+b'''#include "guilib/TextureManager.h"
#include "texture_platform.hpp"
#include "utils/StringUtils.h"
#include "kodi_clog_original.h"
#include <algorithm>
#include <mutex>
#include <utility>
'''+native
 for name,v in (("guilib/TextureManager.h",hdr),("guilib/TextureManager-local.cpp",native)):
  p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
  rows.append("stage "+name+" "+hashlib.sha256(v).hexdigest())
 # Exact EndsWithNoCase overloads; existing same-TU exact ToLowerAscii.
 u=(src/"xbmc/utils/StringUtils.cpp").read_bytes()
 if hashlib.sha1(b"blob "+str(len(u)).encode()+b"\0"+u).hexdigest()!="2c77e58ebd70a151a6739fb5227a2bd8d72243cd":raise ValueError("StringUtils")
 a,b=b"bool StringUtils::EndsWithNoCase(const std::string &str1, const std::string &str2)",b"std::vector<std::string> StringUtils::Split("
 start=u.index(a);end=u.index(b,start);body=u[start:end]
 rows.append("original EndsWithNoCase sha256="+hashlib.sha256(body).hexdigest())
 p=texture/"bundle-string-utils.cpp";p.write_bytes(p.read_bytes()+b"\n#include <cstring>\n"+body)
 rows.append("final bundle-string-utils.cpp "+hashlib.sha256(p.read_bytes()).hexdigest())
 proof.write_text("\n".join(rows)+"\n")
 print("KODI_GUI_TEXTURE_MANAGER_LOCAL_SOURCE_STAGE_PASS")
if __name__=="__main__":main(*(Path(x) for x in sys.argv[1:]))
