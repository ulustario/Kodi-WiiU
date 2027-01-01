#!/usr/bin/env python3
"""Stage del ramo originale Parse con encoding esplicito, guard diagnostico."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={"xbmc/utils/XBMCTinyXML.cpp":"612ddf21118809fb1ad78ea9942c54cc73a4c451",
       "xbmc/utils/XBMCTinyXML.h":"2f4e1888da1963904cd7b6336d0c510ec3167be2",
       "xbmc/utils/StringUtils.cpp":"2c77e58ebd70a151a6739fb5227a2bd8d72243cd",
       "xbmc/utils/StringUtils.h":"65471f9725001d870797cfb0c56e9c3bc05d17da"}
def main():
    source=Path(sys.argv[1]).resolve(); stage=Path(sys.argv[2]).resolve()
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    lines=["source="+PIN];data={}
    for path,sha in BLOBS.items():
        b=(source/path).read_bytes();assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha,path
        data[path]=b;lines.append("blob "+sha+" "+path)
    def exact(p,a,b,first,last):
        v=data[p].splitlines(keepends=True)[a-1:b]
        assert len(v)==b-a+1 and v[0].strip()==first and v[-1].strip()==last
        raw=b"".join(v);lines.append(f"exact {p}:{a}-{b} sha256="+hashlib.sha256(raw).hexdigest());return raw
    p="xbmc/utils/XBMCTinyXML.cpp";st="xbmc/utils/StringUtils.cpp"
    body=b'#include "utils/XBMCTinyXML.h"\n#include "utils/StringUtils.h"\n#include <algorithm>\n'
    body+=exact(p,38,42,b'CXBMCTinyXML::CXBMCTinyXML(const std::string& documentName, const std::string& documentCharset)',b'}')
    raw=exact(p,129,139,b'bool CXBMCTinyXML::Parse(const std::string& data, TiXmlEncoding encoding /*= TIXML_DEFAULT_ENCODING */)',b'}')
    # Il gate diagnostico accetta solo gli encoding espliciti implementati;
    # il ramo originale UNKNOWN non viene emulato e non muta lo stato.
    insert=b'  if (encoding != TIXML_ENCODING_UTF8 && encoding != TIXML_ENCODING_LEGACY)\n    return false; // diagnostic unsupported encoding, no fallback\n'
    head,tail=raw.split(b'{\n',1)
    body+=head+b'{\n'+insert+tail+b'  return false; // unreachable after gate guard\n}\n'
    lines.append("diagnostic guard only explicit UTF8/LEGACY; original explicit branch exact; no UNKNOWN or language fallback")
    body+=b"namespace {\n"+exact(st,84,87,b'[[nodiscard]] constexpr char ToUpperAscii(char c)',b'}')+b"}\n"
    body+=exact(st,373,377,b'template<typename Str, typename Fn>',b'}')
    body+=exact(st,393,396,b'void StringUtils::ToUpper(std::string &str)',b'}')
    lines.append("stage sha256="+hashlib.sha256(body).hexdigest())
    (stage/"xml_explicit_original.cpp").write_bytes(body)
    (stage/"xml-explicit-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_XML_EXPLICIT_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
