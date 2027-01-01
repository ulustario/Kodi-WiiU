#!/usr/bin/env python3
"""Generate controlled original silent fixture files for host/Cemu SD only."""
import hashlib
from pathlib import Path
import re,sys
def main():
    hdr=Path(sys.argv[1]).read_text()
    content=hdr.split("fixture_mp4[]={",1)[1].split("};",1)[0]
    data=bytes(int(x,16) for x in re.findall(r"0x([0-9a-f]{2})\b",content))
    assert len(data)==10061 and hashlib.sha256(data).hexdigest()=="6c0b60742cb199f82d435c61f5524b6c3e76b6d4e0d082ddb687ddcd4cd2dbbb"
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    (out/"sample.mp4").write_bytes(data)
    (out/"tiny.mp4").write_bytes(b"tiny")
    (out/"malformed.mp4").write_bytes(b"X"*64)
    with (out/"oversize.mp4").open("wb") as f:f.truncate(16777217)
    print("KODI_WIIU_LOCAL_FILE_FIXTURE_SOURCE_PASS")
if __name__=="__main__":main()
