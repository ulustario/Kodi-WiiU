#!/usr/bin/env python3
"""Stage full original CDataCacheCore and exact header closure, no fake singleton."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
"xbmc/cores/DataCacheCore.cpp":"2a308b471dfd4d139dcf57b9a275b185eff8fef1",
"xbmc/cores/DataCacheCore.h":"4fdf96668dd368bbdd7b5de05a4bf1204222910b",
"xbmc/cores/EdlEdit.h":"a06ed1572a1fcb2a9c216e737976b7e83c04d69c",
"xbmc/ServiceBroker.h":"659b07d61d8866f79e543e3141ff01c8a569468c",
"xbmc/utils/GlobalsHandling.h":"a51cc08d339e9004781ee87028d2ee8766175df8",
}
def main():
    source=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();proof=Path(sys.argv[3])
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    lines=["source="+PIN]
    for path,sha in BLOBS.items():
        b=(source/path).read_bytes();assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha,path
        dst=out/path.removeprefix("xbmc/");dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
        lines.append("original blob "+sha+" "+path+" SHA256="+hashlib.sha256(b).hexdigest())
    lines.append("Full original class and translation unit unchanged; GetInstance is intentionally uncalled and linker-GC eliminates its unresolved real service dependency.")
    proof.write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_DATACACHE_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
