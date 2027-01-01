#!/usr/bin/env python3
"""Source-first next local CTextureBundle wrapper and file enumeration."""
import hashlib,sys
from pathlib import Path
BLOBS={"xbmc/guilib/TextureBundle.cpp":"7e7417973a0979c171b13108e1df79e00de063b9","xbmc/guilib/TextureBundle.h":"8227949f9f7bf18dc323f79bfc9edcf466bb7874",
"xbmc/guilib/TextureBundleXBT.cpp":"f557d28a269684a76179ea9975f86a80326822c4","xbmc/utils/StringUtils.cpp":"2c77e58ebd70a151a6739fb5227a2bd8d72243cd"}
def main(src,out,proof):
 data={}
 for p,sha in BLOBS.items():
  b=(src/p).read_bytes()
  if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=sha:raise ValueError(p)
  data[p]=b
 def replace(b,a,v):
  if b.count(a)!=1:raise ValueError(a)
  return b.replace(a,v,1)
 h=data["xbmc/guilib/TextureBundle.h"]
 h=replace(h,b"  void Close();",b"  bool OpenLocalBundle(const std::string& path);\n  void Close();")
 c=data["xbmc/guilib/TextureBundle.cpp"]
 c+=b"""\n// Esplicita apertura locale, mantenendo wrapper originale.
bool CTextureBundle::OpenLocalBundle(const std::string& path)
{
  if (!m_tbXBT.OpenLocalBundle(path))
    return false;
  m_useXBT = true;
  return true;
}
"""
 x=data["xbmc/guilib/TextureBundleXBT.cpp"]
 a,b=b"bool CTextureBundleXBT::HasFile(",b"std::optional<CTextureBundleXBT::Texture> CTextureBundleXBT::LoadTexture("
 methods=x[x.index(a):x.index(b)];proof_rows=["original HasFile/GetTexturesFromPath sha256="+hashlib.sha256(methods).hexdigest()]
 methods=replace(methods,b"if ((m_XBTFReader == nullptr || !m_XBTFReader->IsOpen()) && !OpenBundle())\n    return false;",b"if (m_XBTFReader == nullptr || !m_XBTFReader->IsOpen())\n    return false;")
 methods=replace(methods,b"if (!OpenBundle())",b"if (!OpenLocalBundle(std::string(m_path)))")
 methods=replace(methods,b"if ((m_XBTFReader == nullptr || !m_XBTFReader->IsOpen()) && !OpenBundle())\n    return {};",b"if (m_XBTFReader == nullptr || !m_XBTFReader->IsOpen())\n    return {};")
 methods=replace(methods,b"  URIUtils::AddSlashAtEnd(testPath);",b"""  // Percorso relativo normalizzato; nessuna risoluzione URI/VFS.
  if (testPath.find("://") != std::string::npos)
    return {};
  if (testPath.empty() || testPath.back() != '/')
    testPath += '/';""")
 u=data["xbmc/utils/StringUtils.cpp"];lower=u[u.index(b"[[nodiscard]] constexpr char ToLowerAscii"):u.index(b"/*!\n * Locale unaware version of toupper")]
 start=u[u.index(b"bool StringUtils::StartsWithNoCase(const std::string &str1, const std::string &str2)"):u.index(b"bool StringUtils::EndsWith(const std::string &str1, const std::string &str2)")]
 proof_rows.append("original StartsWithNoCase sha256="+hashlib.sha256(start).hexdigest())
 for name,value in (("guilib/TextureBundle.h",h),("guilib/TextureBundle.cpp",c)):
  f=out/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(value)
  proof_rows.append("stage "+name+" "+hashlib.sha256(value).hexdigest())
 p=out/"guilib/TextureBundleXBT.cpp";p.write_bytes(p.read_bytes()+b"\n"+methods)
 proof_rows.append("final "+str(p.relative_to(out))+" "+hashlib.sha256(p.read_bytes()).hexdigest())
 p=out/"bundle-string-utils.cpp";p.write_bytes(p.read_bytes()+b"\nnamespace {\n"+lower+b"}\n"+start)
 proof_rows.append("final "+str(p.relative_to(out))+" "+hashlib.sha256(p.read_bytes()).hexdigest())
 proof.write_text("\n".join(proof_rows)+"\n")
 print("KODI_LOCAL_TEXTUREBUNDLE_WRAPPER_STAGE_PASS")
if __name__=="__main__":main(*(Path(x) for x in sys.argv[1:]))
