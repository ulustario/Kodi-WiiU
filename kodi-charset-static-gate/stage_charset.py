#!/usr/bin/env python3
"""Stage limitato dei veri metodi statici CCharsetConverter: nessun singleton o servizio GUI."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={"xbmc/utils/CharsetConverter.cpp":"c8ec0529ccb936d83a8aa87fc877fc3d99e7d5ac",
       "xbmc/utils/CharsetConverter.h":"ae956c3bc3c280f516e1f36e7143cb541a51f985",
       "xbmc/settings/lib/ISettingCallback.h":"00fc428c8b45400c417773dd3e409c1a4ba5bc14"}
def main():
    source=Path(sys.argv[1]).resolve(); stage=Path(sys.argv[2]).resolve()
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    lines=["source="+PIN];data={}
    for path,sha in BLOBS.items():
        b=(source/path).read_bytes();assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha,path
        data[path]=b;lines.append("blob "+sha+" "+path)
    # Il macro globale crea davvero una istanza in ciascuna TU, anche senza accessi.\n    # Escludiamo solo le due righe globali nel gate statico, non il corpo della classe.\n    header=data["xbmc/utils/CharsetConverter.h"]\n    global_tail=b"XBMC_GLOBAL_REF(CCharsetConverter,g_charsetConverter);\\n#define g_charsetConverter XBMC_GLOBAL_USE(CCharsetConverter)\\n"\n    assert header.endswith(global_tail) and header.count(global_tail)==1\n    (stage/"utils").mkdir(exist_ok=True)\n    (stage/"utils/CharsetConverter.h").write_bytes(header[:-len(global_tail)])\n    lines.append("gate header exact class; omit only global ref and macro tail; stage header sha256="+hashlib.sha256(header[:-len(global_tail)]).hexdigest())\n    p="xbmc/utils/CharsetConverter.cpp"
    def exact(a,b,first,last):
        v=data[p].splitlines(keepends=True)[a-1:b]
        assert len(v)==b-a+1 and v[0].strip()==first and v[-1].strip()==last
        raw=b"".join(v);lines.append(f"exact {p}:{a}-{b} sha256="+hashlib.sha256(raw).hexdigest());return raw
    # Dichiarazione parziale del helper privato: nessuna istanza, stessi due template.
    # La dichiarazione completa della classe pubblica rimane intatta.
    body=b'#include "utils/CharsetConverter.h"\n#include "kodi_clog_original.h"\n#include <iconv.h>\n#include <cerrno>\n#include <cstdlib>\n#include <cstring>\n'
    body+=exact(59,59,b'#define UTF8_SOURCE "UTF-8"',b'#define UTF8_SOURCE "UTF-8"')
    body+=exact(72,72,b'#define NO_ICONV ((iconv_t)-1)',b'#define NO_ICONV ((iconv_t)-1)')
    body+=exact(268,270,b'class CCharsetConverter::CInnerConverter',b'public:')
    body+=exact(280,284,b'template<class INPUT,class OUTPUT>',b'static bool convert(iconv_t type, int multiplier, const INPUT& strSource, OUTPUT& strDest, bool failOnInvalidChar = false);')+b"};\n"
    body+=exact(291,292,b'const int CCharsetConverter::m_Utf8CharMinSize = 1;',b'const int CCharsetConverter::m_Utf8CharMaxSize = 4;')
    body+=exact(335,354,b'template<class INPUT,class OUTPUT>',b'}')
    body+=exact(358,367,b'struct charPtrPtrAdapter',b'};')
    body+=exact(369,473,b'template<class INPUT,class OUTPUT>',b'}')
    body+=exact(783,813,b'bool CCharsetConverter::ToUtf8(const std::string& strSourceCharset, const std::string& stringSrc, std::string& utf8StringDst, bool failOnBadChar /*= false*/)',b'}')
    (stage/"charset_static_original.cpp").write_bytes(body)
    lines.append("stage bounded private helper declarations; public class and all selected method bodies exact; two global macro lines omitted; no object, global, stdConvert or GUI service")
    lines.append("stage sha256="+hashlib.sha256(body).hexdigest())
    (stage/"charset-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_CHARSET_STATIC_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
