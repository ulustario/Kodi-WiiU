#!/usr/bin/env python3
"""Stage del PCRE wrapper autentico e riparazione XML con UTF8 esplicito."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
    "xbmc/utils/RegExp.cpp": "9667b646a91c306683042ad56011a157cba8f995",
    "xbmc/utils/RegExp.h": "53f6019a8ff602abc92c8f2e84abab912377bba8",
    "xbmc/utils/Utf8Utils.cpp": "a45002a11c85c75062d7ebb8008420a63b6558be",
    "xbmc/utils/Utf8Utils.h": "a29f64a4e90c19e6a4c718b9e4a324ac7f11546b",
    "xbmc/utils/StringUtils.cpp": "2c77e58ebd70a151a6739fb5227a2bd8d72243cd",
    "xbmc/utils/StringUtils.h": "65471f9725001d870797cfb0c56e9c3bc05d17da",
    "xbmc/utils/XBMCTinyXML.cpp": "612ddf21118809fb1ad78ea9942c54cc73a4c451",
    "xbmc/utils/XBMCTinyXML.h": "2f4e1888da1963904cd7b6336d0c510ec3167be2",
    "tools/depends/target/pcre/PCRE-VERSION": "af533d2bc27eee430dfa55dcc61773f4bffb54db",
    "tools/depends/target/pcre/Makefile": "3c682a4949994b595758033d082b28a64c2d9685"
}
def main():
    source=Path(sys.argv[1]).resolve(); stage=Path(sys.argv[2]).resolve()
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    lines=["source="+PIN];data={}
    for path,sha in BLOBS.items():
        b=(source/path).read_bytes()
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha,path
        lines.append("blob "+sha+" "+path);data[path]=b
    def exact(path,a,b,first,last):
        v=data[path].splitlines(keepends=True)[a-1:b]
        assert len(v)==b-a+1 and v[0].strip()==first and v[-1].strip()==last,path
        raw=b"".join(v);lines.append(f"exact {path}:{a}-{b} sha256="+hashlib.sha256(raw).hexdigest())
        return raw
    reg=data["xbmc/utils/RegExp.cpp"]
    assert reg.count(b'#include "log.h"\n')==1
    reg=reg.replace(b'#include "log.h"\n',b'#include "kodi_clog_original.h"\n')
    lines.append("adapt include logger core only")
    su="xbmc/utils/StringUtils.cpp";xml="xbmc/utils/XBMCTinyXML.cpp"
    out={"RegExp.cpp":reg,"Utf8Utils.cpp":data["xbmc/utils/Utf8Utils.cpp"],
         "regex_utils.cpp":b'#include "utils/StringUtils.h"\n'+exact(su,1567,1586,b"int StringUtils::asciidigitvalue(char chr)",b"}"),
         "xml_entity_repair.cpp":b'#include "utils/XBMCTinyXML.h"\n#include "utils/RegExp.h"\n'+
         exact(xml,20,20,b'#define MAX_ENTITY_LENGTH 8 // size of largest entity "&#xNNNN;"',b'#define MAX_ENTITY_LENGTH 8 // size of largest entity "&#xNNNN;"')+
         exact(xml,23,26,b"CXBMCTinyXML::CXBMCTinyXML()",b"}")+
         exact(xml,234,251,b"bool CXBMCTinyXML::InternalParse(const std::string& rawdata, TiXmlEncoding encoding /*= TIXML_DEFAULT_ENCODING */)",b"}")}
    for name,b in out.items():
        (stage/name).write_bytes(b);lines.append("stage "+name+" sha256="+hashlib.sha256(b).hexdigest())
    (stage/"regex-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_PCRE_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
