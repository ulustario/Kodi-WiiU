#!/usr/bin/env python3
"""Stage bundle locale BGRA da classi originali, senza servizi skin/VFS."""
from pathlib import Path
import hashlib,sys
BLOBS={"xbmc/guilib/TextureBundleXBT.h":"304605607fc9dceea9d7ac8da539474d88c15775","xbmc/guilib/TextureBundleXBT.cpp":"f557d28a269684a76179ea9975f86a80326822c4","xbmc/utils/StringUtils.cpp":"2c77e58ebd70a151a6739fb5227a2bd8d72243cd"}
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def replace(data,old,new):
    a,b=old.encode(),new.encode()
    if data.count(a)!=1:raise ValueError("Ancora inattesa "+old[:100])
    return data.replace(a,b,1)
def stage(src,out,proof):
    data={};lines=[]
    for p,want in BLOBS.items():
        raw=(src/p).read_bytes()
        if blob(raw)!=want:raise ValueError("Blob originale inatteso "+p)
        data[p]=raw;lines.append("original blob "+want+" "+p)
    h=data["xbmc/guilib/TextureBundleXBT.h"];raw=data["xbmc/guilib/TextureBundleXBT.cpp"]
    def pick(a,b=None):
        a=a.encode();b=b.encode() if b else None
        if raw.count(a)!=1 or (b and raw.count(b)!=1):raise ValueError("Ancora sorgente inattesa")
        v=raw[raw.index(a):raw.index(b)] if b else raw[raw.index(a):]
        lines.append("exact original "+a.decode()+" sha256="+hashlib.sha256(v).hexdigest())
        return v
    h=replace(h,'#include "Texture.h"','#include "guilib/Texture.h"')
    h=replace(h,"  void CloseBundle();","  // Apertura locale esplicita, senza risoluzione di skin.\n  bool OpenLocalBundle(const std::string& path);\n  void CloseBundle();")
    ctor=pick("CTextureBundleXBT::CTextureBundleXBT()","void CTextureBundleXBT::CloseBundle()")
    close=pick("void CTextureBundleXBT::CloseBundle()","bool CTextureBundleXBT::OpenBundle()")
    close=replace(close,"    XFILE::CXbtManager::GetInstance().Release(CURL(m_path));","    CURL url;\n    url.SetFileName(m_path);\n    XFILE::CXbtManager::GetInstance().Release(url);")
    load=pick("std::optional<CTextureBundleXBT::Texture> CTextureBundleXBT::LoadTexture(","std::optional<CTextureBundleXBT::Animation> CTextureBundleXBT::LoadAnim(")
    anim=pick("std::optional<CTextureBundleXBT::Animation> CTextureBundleXBT::LoadAnim(","std::unique_ptr<CTexture> CTextureBundleXBT::ConvertFrameToTexture(")
    def guard(data):return replace(data,"  std::string name = Normalize(filename);","  if (!m_XBTFReader || !m_XBTFReader->IsOpen())\n    return {};\n\n  std::string name = Normalize(filename);")
    load=guard(load);anim=guard(anim)
    anim=replace(anim,"  size_t nTextures = file.GetFrames().size();","""  if (file.GetLoop() > std::numeric_limits<int>::max())
    return {};
  uint64_t animationBytes = 0;
  for (const auto& frame : file.GetFrames())
  {
    auto layout = kodi_local_bundle::Validate(frame, kodi_texture_platform::GetMaxTextureSize());
    if (!layout || layout->aligned > 4 * kodi_local_bundle::FrameBudget - animationBytes)
      return {};
    animationBytes += layout->aligned;
  }
  size_t nTextures = file.GetFrames().size();""")
    convert=pick("std::unique_ptr<CTexture> CTextureBundleXBT::ConvertFrameToTexture(","void CTextureBundleXBT::SetThemeBundle(")
    convert=replace(convert,"  // found texture - allocate the necessary buffers","""  const auto layout = kodi_local_bundle::Validate(frame, kodi_texture_platform::GetMaxTextureSize());
  if (!layout)
  {
    CLog::Log(LOGERROR, "Error loading texture: {}: Invalid local BGRA layout", name);
    return {};
  }
  // found texture - allocate the necessary buffers""")
    convert=replace(convert,"  texture->LoadFromMemory(frame.GetWidth(), frame.GetHeight(), 0, frame.GetFormat(),\n                          frame.HasAlpha(), buffer.data());","""  if (!texture || !texture->LoadFromMemory(frame.GetWidth(), frame.GetHeight(), 0,
                                         frame.GetFormat(), frame.HasAlpha(), buffer.data()) ||
      !texture->GetPixels() || texture->GetWidth() != frame.GetWidth() ||
      texture->GetHeight() != frame.GetHeight())
    return {};""")
    tail=pick("void CTextureBundleXBT::SetThemeBundle(")
    local=b"""// Confine locale esplicito, non skin/settings/VFS.
bool CTextureBundleXBT::OpenLocalBundle(const std::string& path)
{
  if (m_themeBundle || path.empty() || path.find("://") != std::string::npos ||
      path.find('\\0') != std::string::npos)
    return false;
  CloseBundle();
  m_XBTFReader.reset();
  m_path = path;
  CURL url;
  url.SetFileName(m_path);
  if (!XFILE::CXbtManager::GetInstance().GetReader(url, m_XBTFReader))
    return false;
  m_TimeStamp = m_XBTFReader->GetLastModificationTimestamp();
  if (lzo_init() != LZO_E_OK)
  {
    CloseBundle();
    m_XBTFReader.reset();
    return false;
  }
  return true;
}

"""
    notice=b"".join(raw.splitlines(keepends=True)[:8])
    body=notice+b'''#include "guilib/TextureBundleXBT.h"
#include "guilib/XBTFReader.h"
#include "filesystem/XbtManager.h"
#include "URL.h"
#include "utils/StringUtils.h"
#include "kodi_clog_original.h"
#include "texture_platform.hpp"
#include "bundle_layout.hpp"
#include <limits>
#include <lzo/lzo1x.h>
#include <lzo/lzoconf.h>
'''+ctor+close+local+load+anim+convert+tail
    string_source=data["xbmc/utils/StringUtils.cpp"]
    a,b=b"int StringUtils::Replace(std::string &str, char oldChar, char newChar)",b"int StringUtils::Replace(std::string &str, const std::string &oldStr"
    if string_source.count(a)!=1 or string_source.count(b)!=1:raise ValueError("Ancora Replace char inattesa")
    replace_char=string_source[string_source.index(a):string_source.index(b)]
    lines.append("exact original StringUtils::Replace(char) sha256="+hashlib.sha256(replace_char).hexdigest())
    utils=b"".join(string_source.splitlines(keepends=True)[:8])+b'#include "utils/StringUtils.h"\n'+replace_char
    for name,value in (("guilib/TextureBundleXBT.h",h),("guilib/TextureBundleXBT.cpp",body),("bundle-string-utils.cpp",utils)):
      f=out/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(value)
      lines.append("staged SHA256 "+hashlib.sha256(value).hexdigest()+" "+name)
    proof.write_text("\n".join(lines)+"\n")
    print("KODI_LOCAL_BGRA_BUNDLE_SOURCE_STAGE_PASS")
if __name__=="__main__":stage(*(Path(x) for x in sys.argv[1:]))
