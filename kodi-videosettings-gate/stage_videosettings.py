#!/usr/bin/env python3
"""Stage full original CVideoSettings/CVideoSettingsLocked and Map closure."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
"xbmc/cores/VideoSettings.cpp":"ec474b3ff95dd65664a99e0bb113b6adf34fcb63",
"xbmc/cores/VideoSettings.h":"a7135da5d8734e9f7ce89770c82196da71081691",
"xbmc/utils/Map.h":"17af54548f6d028dc168eeb8b3c8076af278f5cd",
}
def main():
    source=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();proof=Path(sys.argv[3])
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    lines=["source="+PIN]
    for path,sha in BLOBS.items():
        b=(source/path).read_bytes();assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha,path
        dst=out/path.removeprefix("xbmc/");dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
        lines.append("original blob "+sha+" "+path+" SHA256="+hashlib.sha256(b).hexdigest())
    lines.append("Full original class, locked class, methods, formatters and Map unchanged.")
    proof.write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_VIDEOSETTINGS_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
