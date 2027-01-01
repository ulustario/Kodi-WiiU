#!/usr/bin/env python3
"""Stage limitato dei veri metodi XML CCharsetDetection, nessun servizio lingua."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={"xbmc/utils/CharsetDetection.cpp":"965af0ab12ab7aa15ea0f2d4bc1b0efc2a8a471f",
       "xbmc/utils/CharsetDetection.h":"d1b9ba9d9041c14103226447dd8c2c0ee9edcf5b",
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
    p="xbmc/utils/CharsetDetection.cpp";st="xbmc/utils/StringUtils.cpp"
    body=b'#include "utils/CharsetDetection.h"\n#include "utils/CharsetConverter.h"\n#include "utils/StringUtils.h"\n#include <algorithm>\n#include <cstring>\n'
    body+=exact(p,22,22,b'const size_t CCharsetDetection::m_XmlDeclarationMaxLength = 250;',b'const size_t CCharsetDetection::m_XmlDeclarationMaxLength = 250;')
    raw=exact(p,32,265,b'std::string CCharsetDetection::GetBomEncoding(const char* const content, const size_t contentLength)',b'}')
    # Unica qualificazione esplicita: ToUtf8 e' statico nel vero header.
    # Nessuna istanza fittizia o valutazione del getter globale.
    assert raw.count(b'g_charsetConverter.ToUtf8')==1
    body+=raw.replace(b'g_charsetConverter.ToUtf8',b'CCharsetConverter::ToUtf8')
    lines.append("explicit static qualification g_charsetConverter.ToUtf8 -> CCharsetConverter::ToUtf8 (singleton getter not evaluated)")
    body+=b"namespace {\n"+exact(st,84,87,b'[[nodiscard]] constexpr char ToUpperAscii(char c)',b'}')+b"}\n"
    body+=exact(st,373,377,b'template<typename Str, typename Fn>',b'}')
    body+=exact(st,393,396,b'void StringUtils::ToUpper(std::string &str)',b'}')
    body+=exact(st,705,720,b'bool StringUtils::StartsWith(const std::string &str1, const char *s2)',b'}')
    body+=exact(st,744,749,b'bool StringUtils::EndsWith(const std::string &str1, const std::string &str2)',b'}')
    body+=exact(st,751,757,b'bool StringUtils::EndsWith(const std::string &str1, const char *s2)',b'}')
    (stage/"charset_detect_original.cpp").write_bytes(body)
    lines.append("stage sha256="+hashlib.sha256(body).hexdigest())
    (stage/"charset-detect-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_CHARSET_DETECT_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
