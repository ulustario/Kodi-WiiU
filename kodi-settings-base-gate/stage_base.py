#!/usr/bin/env python3
"""Stage del CSettingsBase originale intero, con chiusura charset non collegata."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={"xbmc/settings/SettingsBase.cpp":"a118a3652ae3af169be47d9fa1536e842caf536c","xbmc/settings/SettingsBase.h":"209b6cc13a300726814819db045f18507b6601a5"}
def main():
    source=Path(sys.argv[1]).resolve(); stage=Path(sys.argv[2]).resolve()
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    lines=["source="+PIN]
    for path,sha in BLOBS.items():
        b=(source/path).read_bytes()
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha,path
        lines.append("blob "+sha+" "+path)
        if path.endswith(".cpp"):
            (stage/Path(path).name).write_bytes(b)
            lines.append("stage original complete SettingsBase.cpp sha256="+hashlib.sha256(b).hexdigest())
    (stage/"settings-base-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_SETTINGS_BASE_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
