#!/usr/bin/env python3
"""Stage XbtManager vero, CURL/UrlOptions/Variant reali, confine file locale."""
from pathlib import Path
import hashlib,sys,subprocess
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
 "xbmc/filesystem/XbtManager.cpp":"0346add1cec1ae72ac5a5d93faf32a85a5b3de3e",
 "xbmc/filesystem/XbtManager.h":"e04f7e7ceaed7098002e4fd2fde310ae33d2278b",
 "xbmc/URL.cpp":"99b661e36f835d696f29bc18c6d5541d322843f4",
 "xbmc/URL.h":"ae84335cc74ff3348bedd39c94fa48b407259e5d",
 "xbmc/utils/UrlOptions.cpp":"389d08dbad5094dbc908e02c849d6d55441011d3",
 "xbmc/utils/UrlOptions.h":"1fa7ac60cfbfd15deb9baf94e1ae244c4984882f",
 "xbmc/utils/Variant.cpp":"dcf4f786afc66fd3c2491c7a1b18ebdb73edc972",
 "xbmc/utils/Variant.h":"0332048126305f3240fde3373c7f09454737feeb",
 "xbmc/utils/StringUtils.cpp":"2c77e58ebd70a151a6739fb5227a2bd8d72243cd",
}
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def stage(src,output,proof):
    data={};lines=[]
    for p,sha in BLOBS.items():
        raw=(src/p).read_bytes()
        if blob(raw)!=sha:raise ValueError("Blob originale inatteso "+p)
        data[p]=raw
        lines.append(f"original blob {sha} {p}")
    def write(path,value):
        dst=output/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(value)
        lines.append(f"stage sha256 {hashlib.sha256(value).hexdigest()} {path}")
    def exact(path,start,end):
        raw=data[path]
        a=start.encode();b=end.encode()
        if raw.count(a)!=1 or raw.count(b)!=1 or raw.index(a)>=raw.index(b):raise ValueError("Ancora fonte inattesa "+start)
        v=raw[raw.index(a):raw.index(b)]
        lines.append(f"exact {path} {start} sha256={hashlib.sha256(v).hexdigest()}")
        return v
    def replace_one(data,before,after):
        if data.count(before)!=1:raise ValueError("Ancora adattamento inattesa")
        return data.replace(before,after,1)
    for p in ("xbmc/filesystem/XbtManager.h","xbmc/URL.h","xbmc/utils/UrlOptions.h","xbmc/utils/Variant.h","xbmc/utils/Variant.cpp"):
        write(p.removeprefix("xbmc/"),data[p])
    p="xbmc/filesystem/XbtManager.cpp";raw=data[p]
    # Include esplicita: il ramo nativo OSMutex non importa <mutex> via pthread.
    raw=replace_one(raw,b"#include <utility>\n",b"#include <mutex>\n#include <utility>\n")
    # Per il primo gate, niente VFS o parsing URL simulato. Il ramo locale
    # corrisponde alla prima riga del vero CURL::Get() (m_strFileName).
    # GetHostName del vero CURL resta il percorso del bundle xbt.
    raw=replace_one(raw,b"""  if (path.IsProtocol("xbt"))
    return path.GetHostName();

  return path.Get();
""",b"""#if defined(KODI_XBT_LOCAL_ONLY)
  std::string filePath;
  if (path.IsProtocol("xbt"))
    filePath = path.GetHostName();
  else if (path.GetProtocol().empty())
    filePath = path.GetFileName();
  else
    return {};
  if (filePath.find("://") != std::string::npos || filePath.find('\\0') != std::string::npos)
    return {};
  return filePath;
#else
  if (path.IsProtocol("xbt"))
    return path.GetHostName();

  return path.Get();
#endif
""")
    write("filesystem/XbtManager.cpp",raw)
    p="xbmc/utils/UrlOptions.cpp"
    raw=replace_one(data[p],b'#include "utils/log.h"',b'#include "kodi_clog_original.h"')
    write("utils/UrlOptions.cpp",raw)
    p="xbmc/URL.cpp";notice=b"".join(data[p].splitlines(keepends=True)[:8])
    # Dichiarazione completa originale CURL.h; i soli corpi con dipendenze
    # effettive del gate sono selezionati. Nessun Parse/Get/VFS fittizio.
    code=notice+b'''#include "URL.h"
#include "utils/StringUtils.h"
#include <charconv>
#include <iterator>
#include <system_error>
#include <fmt/xchar.h>
'''
    for a,b in (("CURL::~CURL() = default;","void CURL::Reset()"),
                ("void CURL::SetFileName(","void CURL::SetOptions("),
                ("char CURL::GetDirectorySeparator() const","std::string CURL::Get() const"),
                ("std::string CURL::Decode(","void CURL::GetOptions(")):
        code+=exact(p,a,b)
    write("URL-local.cpp",code)
    p="xbmc/utils/StringUtils.cpp";notice=b"".join(data[p].splitlines(keepends=True)[:8])
    code=notice+b'''#include "utils/StringUtils.h"
#include <algorithm>
#include <cctype>
#include <iterator>
namespace {
'''+exact(p,"[[nodiscard]] constexpr char ToLowerAscii","/*!\n * Locale unaware version of toupper")+b"}\n"
    code+=exact(p,"template<typename Str, typename Fn>","std::string StringUtils::ToUpper(const std::string& str)")
    code+=exact(p,"void StringUtils::ToLower(std::string &str)","void StringUtils::ToLower(std::wstring &str)")
    code+=exact(p,"std::string& StringUtils::Trim(std::string &str)","int StringUtils::ReturnDigits(")
    code+=exact(p,"std::vector<std::string> StringUtils::Split(const std::string& input, const std::string& delimiter","std::vector<std::string> StringUtils::Split(const std::string& input, const char delimiter")
    write("manager-string-utils.cpp",code)
    proof.write_text("\n".join(lines)+"\n")
    print("KODI_XBT_MANAGER_SOURCE_STAGE_PASS")
def main(src,output,proof):
    head=subprocess.check_output(["git","-c","safe.directory="+str(src.resolve()),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if head!=PIN:raise ValueError("Pin Kodi inatteso")
    stage(src,output,proof)
if __name__=="__main__":main(*(Path(x) for x in sys.argv[1:]))
