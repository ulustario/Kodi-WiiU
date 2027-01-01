#!/usr/bin/env python3
"""Stage del metodo protetto originale TryParse, nessun servizio lingua."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={"xbmc/utils/XBMCTinyXML.cpp":"612ddf21118809fb1ad78ea9942c54cc73a4c451",
       "xbmc/utils/XBMCTinyXML.h":"2f4e1888da1963904cd7b6336d0c510ec3167be2"}
def main():
    source=Path(sys.argv[1]).resolve(); stage=Path(sys.argv[2]).resolve()
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    lines=["source="+PIN];data={}
    for path,sha in BLOBS.items():
        b=(source/path).read_bytes();assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha,path
        data[path]=b;lines.append("blob "+sha+" "+path)
    p="xbmc/utils/XBMCTinyXML.cpp";v=data[p].splitlines(keepends=True)[203:232]
    assert len(v)==29 and v[0].strip()==b'bool CXBMCTinyXML::TryParse(const std::string& data, const std::string& tryDataCharset)' and v[-1].strip()==b'}'
    raw=b"".join(v);lines.append("exact "+p+":204-232 sha256="+hashlib.sha256(raw).hexdigest())
    assert raw.count(b'g_charsetConverter.ToUtf8')==1
    body=b'#include "utils/XBMCTinyXML.h"\n#include "utils/CharsetConverter.h"\n'+raw.replace(b'g_charsetConverter.ToUtf8',b'CCharsetConverter::ToUtf8')
    lines.append("explicit static qualification g_charsetConverter.ToUtf8 -> CCharsetConverter::ToUtf8 (singleton getter not evaluated)")
    lines.append("stage sha256="+hashlib.sha256(body).hexdigest())
    (stage/"xml_tryparse_original.cpp").write_bytes(body)
    (stage/"xml-tryparse-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_XML_TRYPARSE_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
