#!/usr/bin/env python3
"""Stage only original special:// local branches with explicit diagnostic scope."""
from pathlib import Path
import hashlib,subprocess,sys
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
pin="a3a448d26b8d560a65655dab2cd122994dc4e146"
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==pin
def load(p):
    data=(src/p).read_bytes()
    assert data==subprocess.check_output(["git","-C",str(src),"show",pin+":"+p])
    print("original",p,hashlib.sha256(data).hexdigest())
    return data.decode()
def cut(s,a,b):
    assert s.count(a)==1,a
    start=s.index(a);value=s[start:s.index(b,start+len(a))]
    print("exact",a.strip().splitlines()[0],hashlib.sha256(value.encode()).hexdigest())
    return value
url=load("xbmc/URL.cpp");u=load("xbmc/utils/URIUtils.cpp");util=load("xbmc/Util.cpp")
s=load("xbmc/utils/StringUtils.cpp");sp=load("xbmc/filesystem/SpecialProtocol.cpp");g=load("xbmc/SystemGlobals.cpp")
# Original Curl reset/prefix + selected special virtual-path dispatch.
curl=cut(url,"void CURL::Reset()","void CURL::Parse(")
curl+=cut(url,"void CURL::Parse(std::string strURL1)","  if (iPos == std::string::npos)")
curl+='  if (iPos == std::string::npos || strURL.substr(0,iPos) != "special") return;\n'
curl+=cut(url,"    SetProtocol(strURL.substr(0, iPos));","  // virtual protocols").replace("  }\n\n","\n")
curl+='  if (!IsProtocol("special")) return;\n'
curl+=cut(url,"    SetFileName(std::move(strURL).substr(iPos));","  if (IsProtocol(\"udf\")").replace("  }\n\n","\n")
curl+="}\n"
# Exact original helpers with local-only URL branches explicitly rejected, not generalized.
uri=cut(u,"bool URIUtils::IsURL(const std::string& strFile)","bool URIUtils::IsFTP(")
uri+=cut(u,"bool URIUtils::IsDOSPath(const std::string &path)","std::string URIUtils::AppendSlash")
uri+="void URIUtils::AddSlashAtEnd(std::string& strFolder)\n{\n  if (IsURL(strFolder)) return;\n"
uri+=cut(u,"  if (!HasSlashAtEnd(strFolder))","bool URIUtils::HasSlashAtEnd(")
uri+="bool URIUtils::HasSlashAtEnd(const std::string& strFile, bool checkURL)\n{\n  if (strFile.empty() || (checkURL && IsURL(strFile))) return false;\n"
uri+=cut(u,"  char kar = strFile.c_str()[strFile.size() - 1];","void URIUtils::RemoveSlashAtEnd(")
uri+="std::string URIUtils::AddFileToFolder(const std::string& strFolder,const std::string& strFile)\n{\n  if (IsURL(strFolder)) return {};\n"
uri+=cut(u,"  std::string strResult = strFolder;","std::string URIUtils::GetDirectory(")
utilbody=cut(util,"std::string CUtil::ValidatePath(std::string path","void CUtil::SplitParams(")
# Use original static map, real setters and branch. No service-backed roots or recursion.
mapping=cut(g,"std::map<std::string, std::string> CSpecialProtocol::m_pathMap;","\n\n#include \"filesystem/ZipManager.h\"")
special=mapping+"\n"+cut(sp,"void CSpecialProtocol::SetProfilePath(","void CSpecialProtocol::SetXBMCPath(")
special+=cut(sp,"void CSpecialProtocol::SetHomePath(","void CSpecialProtocol::SetUserHomePath(")
special+=cut(sp,"void CSpecialProtocol::SetMasterProfilePath(","void CSpecialProtocol::SetTempPath(")
special+=cut(sp,"void CSpecialProtocol::SetPath(","std::string CSpecialProtocol::GetPath(")
i=sp.index("std::string CSpecialProtocol::GetPath(")
special+=sp[i:sp.index("\n}",i)+2]+"\n"
# Retain original string overload, with diagnostic guard before CURL parse.
text=cut(sp,"std::string CSpecialProtocol::TranslatePath(const std::string &path)","std::string CSpecialProtocol::TranslatePath(const CURL &url)")
text=text.replace("  CURL url(path);","  if (path.rfind(\"special://\",0) != 0 || path.find('\\\\') != std::string::npos) return {};\n  CURL url(path);").replace("    return path;","    return {};")
special+=text
special+="std::string CSpecialProtocol::TranslatePath(const CURL &url)\n{\n  if (!url.IsProtocol(\"special\") || !url.GetHostName().empty() || !url.GetDomain().empty() || !url.GetUserName().empty() || !url.GetPassWord().empty() || !url.GetOptions().empty() || !url.GetProtocolOptions().empty() || url.HasPort()) return {};\n"
special+=cut(sp,"  const std::string& FullFileName = url.GetFileName();","  if (RootDir == \"subtitles\")")
special+='  if (RootDir != "masterprofile" && RootDir != "profile" && RootDir != "home") return {};\n'
special+='  if (FileName.empty() || FileName.front() == \'/\') return {};\n'
special+=cut(sp,"    std::string basePath = GetPath(RootDir);","  // check if we need to recurse in").replace("  }\n\n","\n")
# Explicit diagnostic ownership check uses the already verified sibling local fixture policy.
special+='  CURL local; local.SetFileName(translatedPath);\n  if (!KodiLocalVfsProfile::Allowed(local)) return {};\n'
special+=cut(sp,"  // Validate the final path, just in case","std::string CSpecialProtocol::TranslatePathConvertCase")
(out/"special-original-local.cpp").write_text(
    "#include \"filesystem/SpecialProtocol.h\"\n#include \"URL.h\"\n#include \"Util.h\"\n"
    "#include \"utils/URIUtils.h\"\n#include \"utils/StringUtils.h\"\n#include \"kodi_clog_original.h\"\n#include \"local_profile.h\"\n"
    +curl+uri+utilbody+special)
# These two exact helpers need ToLowerAscii already present in prior staged StringUtils-local.
p=out/"StringUtils-local.cpp"
p.write_text(p.read_text()+cut(s,"int StringUtils::Replace(std::string &str, char oldChar","int StringUtils::Replace(std::string &str, const std::string &oldStr")
             +cut(s,"bool StringUtils::StartsWithNoCase(const std::string &str1, const std::string &str2)","bool StringUtils::EndsWith("))
