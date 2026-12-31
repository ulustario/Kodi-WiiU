#!/usr/bin/env python3
"""File reali XBT v2 compressi dal LZO upstream, con errori separati."""
from pathlib import Path
import hashlib,struct,sys
def pack(payload,unpacked):
    # Un file, un frame 8x8 BGRA. Header 313 bytes, little-endian.
    return (b"XBTF2"+struct.pack("<I",1)+b"textures/stripes.png".ljust(256,b"\0")
        +struct.pack("<II",0,1)+struct.pack("<IIIQQIQ",8,8,0x10,len(payload),unpacked,0,313)+payload)
def main(packed,out):
    raw=packed.read_bytes()
    if not 4<len(raw)<256:raise ValueError("LZO fixture size")
    # Troncamento del flusso ma header/offset coerente: il vero reader apre,
    # poi lzo1x_decompress_safe deve fallire o rilevare la lunghezza errata.
    files={"packed-valid.xbt":pack(raw,256),
           "packed-truncated.xbt":pack(raw[:-2],256),
           "packed-corrupt.xbt":pack(b"\xff",256),
           "packed-size-small.xbt":pack(raw,255),
           "packed-size-large.xbt":pack(raw,257)}
    for name,data in files.items():(out/name).write_bytes(data)
    for p in sorted(out.glob("*.xbt")):print(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name)
if __name__=="__main__":main(*(Path(x) for x in sys.argv[1:]))
