#!/usr/bin/env python3
"""Stage aggiuntivo: funzioni originali, senza componenti GUI/charset o UUID fittizi."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
    "xbmc/settings/SettingControl.cpp": "3c73b8997c58e95a44460b6749dced2f5f5a12eb",
    "xbmc/settings/SettingControl.h": "c86f040e346992442bb122218c9cb37a6771796f",
    "xbmc/settings/SettingsValueXmlSerializer.cpp": "42f83e31b84e701673fedf3148d3d2fe9bbd639c",
    "xbmc/settings/SettingsValueXmlSerializer.h": "010c03677530ab51bb01b9db345d98226fffdffb",
    "xbmc/settings/SettingUtils.cpp": "c6909320688a59235152347d08f42ff9c44c4458",
    "xbmc/settings/SettingUtils.h": "d7e456bb1ff2ca47b1fe7b956780c5207400c052",
    "xbmc/utils/XBMCTinyXML.cpp": "612ddf21118809fb1ad78ea9942c54cc73a4c451"
}
def main():
    source=Path(sys.argv[1]).resolve(); stage=Path(sys.argv[2]).resolve()
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    lines=["source="+PIN]
    for path,sha in BLOBS.items():
        b=(source/path).read_bytes()
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha,path
        lines.append("blob "+sha+" "+path)
        if path.endswith(".h"):continue
        if path.endswith("XBMCTinyXML.cpp"):
            ctor=b"".join(b.splitlines(keepends=True)[22:26])
            assert ctor==b"CXBMCTinyXML::CXBMCTinyXML()\n: TiXmlDocument()\n{\n}\n"
            lines.append("exact original default ctor 23-26 sha256="+hashlib.sha256(ctor).hexdigest())
            b=b'#include "utils/XBMCTinyXML.h"\n'+ctor
        elif b'#include "utils/log.h"\n' in b:
            assert b.count(b'#include "utils/log.h"\n')==1
            b=b.replace(b'#include "utils/log.h"\n',b'#include "kodi_clog_original.h"\n')
            lines.append("adapt include logger core "+path)
        name=Path(path).name
        (stage/name).write_bytes(b)
        lines.append("stage "+name+" sha256="+hashlib.sha256(b).hexdigest())
    (stage/"controls-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_SETTINGS_CONTROLS_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
