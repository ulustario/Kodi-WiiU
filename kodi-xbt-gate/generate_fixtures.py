#!/usr/bin/env python3
"""Genera soltanto asset sintetici XBT v2, byte little-endian e BGRA."""
from pathlib import Path
import hashlib
import struct
import sys
CLOCK=bytes((32,64,255,255,32,255,64,255,255,64,32,255,
             255,255,32,128,64,255,255,64,192,192,192,0))
ANIM0=bytes((0,0,255,255,0,255,0,255,255,0,0,255,255,255,255,255))
ANIM1=bytes((10,20,30,40,50,60,70,80,90,100,110,120,130,140,150,160))
FILES=[("textures/clock.png",0,[(3,2,0x10,0,CLOCK)]),
       ("textures/animation.gif",3,[(2,2,0x10010,17,ANIM0),(2,2,0x10,33,ANIM1)])]
def pack(files):
    header=9+sum(264+40*len(frames) for _,_,frames in files)
    data=b"XBTF2"+struct.pack("<I",len(files));payload=b""
    for name,loop,frames in files:
        name=name.encode("ascii")
        if len(name)>255:raise ValueError("Percorso troppo lungo")
        data+=name.ljust(256,b"\0")+struct.pack("<II",loop,len(frames))
        for w,h,fmt,duration,raw in frames:
            data+=struct.pack("<IIIQQIQ",w,h,fmt,len(raw),len(raw),duration,header+len(payload))
            payload+=raw
    assert len(data)==header
    return data+payload
def mutate(data,offset,value,fmt):
    result=bytearray(data);struct.pack_into(fmt,result,offset,value);return bytes(result)
def fixtures():
    valid=pack(FILES);frame=9+264;assert frame==273
    # Header frame: width+height+fmt=12; packed Q+unpacked Q+duration I+offset Q.
    return {
        "valid.xbt":valid,
        "bad-magic.xbt":b"BAD!"+valid[4:],
        "bad-version.xbt":valid[:4]+b"9"+valid[5:],
        "truncated-header.xbt":valid[:frame+21],
        "truncated-payload.xbt":valid[:-1],
        "overflow-files.xbt":mutate(valid,5,0xffffffff,"<I"),
        "overflow-frames.xbt":mutate(valid,9+256+4,0xffffffff,"<I"),
        "duplicate-path.xbt":pack([FILES[0],(FILES[0][0],FILES[1][1],FILES[1][2])]),
        "before-header.xbt":mutate(valid,frame+32,9,"<Q"),
        "offset64.xbt":mutate(valid,frame+32,0x100000001,"<Q"),
        "packed64.xbt":mutate(valid,frame+12,0xffffffffffffffff,"<Q"),
        "zero-width.xbt":mutate(valid,frame,0,"<I"),
    }
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    for name,data in sorted(fixtures().items()):
        (out/name).write_bytes(data)
        print(hashlib.sha256(data).hexdigest()+"  "+name)
if __name__=="__main__":main(Path(sys.argv[1]))
