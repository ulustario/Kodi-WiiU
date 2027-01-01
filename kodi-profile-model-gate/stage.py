#!/usr/bin/env python3
"""Stage exact ancillary original methods; compile Profile.cpp/XMLUtils.cpp whole."""
import hashlib
from pathlib import Path
import subprocess
import sys
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
pin="a3a448d26b8d560a65655dab2cd122994dc4e146"
assert subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()==pin
def read(p):
    data=(src/p).read_bytes()
    assert data==subprocess.check_output(["git","-C",str(src),"show",pin+":"+p])
    print("original",p,hashlib.sha256(data).hexdigest())
    return data.decode()
for p in ("xbmc/profiles/Profile.cpp","xbmc/profiles/Profile.h","xbmc/utils/XMLUtils.cpp","xbmc/utils/XMLUtils.h"):
    read(p)
s=read("xbmc/utils/StringUtils.cpp");u=read("xbmc/URL.cpp")
def method(data,start,end):
    assert data.count(start)==1
    a=data.index(start); b=data.index(end,a+len(start))
    result=data[a:b]
    print("exact helper",start.strip(),hashlib.sha256(result.encode()).hexdigest())
    return result
parts=[
  "#include \"utils/StringUtils.h\"\n#include \"URL.h\"\n#include <algorithm>\n#include <charconv>\n#include <iterator>\nnamespace {\n",
  method(s,"[[nodiscard]] constexpr char ToLowerAscii(char c)","\n[[nodiscard]] constexpr char ToUpperAscii"),
  "\n}\n",
  method(s,"template<typename Str, typename Fn>","std::string StringUtils::ToUpper"),
  method(s,"void StringUtils::ToLower(std::string &str)","void StringUtils::ToLower(std::wstring"),
  method(s,"int StringUtils::CompareNoCase(const std::string&","std::string StringUtils::Left("),
  method(u,"std::string CURL::Decode(std::string_view","std::string CURL::Encode("),
]
(out/"profile_helpers.cpp").write_text("".join(parts))
