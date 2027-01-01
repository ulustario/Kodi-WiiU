#!/usr/bin/env python3
"""Stage differenziale, nessuna modifica al ramo Kodi originale."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={"xbmc/utils/Utf8Utils.cpp":"a45002a11c85c75062d7ebb8008420a63b6558be","xbmc/utils/Utf8Utils.h":"a29f64a4e90c19e6a4c718b9e4a324ac7f11546b"}
def main():
    source=Path(sys.argv[1]).resolve(); stage=Path(sys.argv[2]).resolve()
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    lines=["source="+PIN];data={}
    for path,sha in BLOBS.items():
        b=(source/path).read_bytes();assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha
        data[path]=b;lines.append("blob "+sha+" "+path)
    raw=data["xbmc/utils/Utf8Utils.cpp"]
    old=b"      && (strU[1] & 0xE0) == 0x80     /* E0=1110 0000, 80=1000 0000 - 9F=1001 1111 */\n      && strU[2] >= 0x90 && strU[2] <= 0xBF         /* 90=1001 0000 - BF=1011 1111 */"
    new=b"      && strU[1] >= 0x90 && strU[1] <= 0xBF         /* 90=1001 0000 - BF=1011 1111 */\n      && (strU[2] & 0xC0) == 0x80                    /* continuation 80-BF, RFC 3629 */"
    assert raw.count(old)==1
    corrected=raw.replace(old,new,1)
    stage.mkdir(parents=True,exist_ok=True)
    (stage/"Utf8Utils-original.cpp").write_bytes(raw)
    (stage/"Utf8Utils-corrected.cpp").write_bytes(corrected)
    lines += ["original sha256="+hashlib.sha256(raw).hexdigest(),"corrected sha256="+hashlib.sha256(corrected).hexdigest(),"only F0 second/third byte condition changed; RFC 3629 section 4"]
    (stage/"utf8-f0-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_UTF8_F0_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
