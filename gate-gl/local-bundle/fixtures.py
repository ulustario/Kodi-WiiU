#!/usr/bin/env python3
"""Bundle XBT sintetici BGRA e LZO upstream, nessun asset proprietario."""
from pathlib import Path
import struct,hashlib,sys
EDGE=((31,13,7,255),(96,160,224,255),(220,90,30,255),(200,20,90,255),(50,210,110,255),(30,180,210,255))
SECOND=((12,34,56,255),(78,90,12,255),(90,12,78,255),(120,66,33,255),(60,110,220,255),(210,30,180,255))
def bgra(colors):return bytes(v for r,g,b,a in colors for v in (b,g,r,a))
def frame(payload,w=3,h=2,fmt=0x10,raw=None,duration=0):return w,h,fmt,payload,len(payload) if raw is None else raw,duration
def bundle(entries):
    offset=9+sum(264+40*len(frames) for _,_,frames in entries)
    headers=bytearray(b"XBTF2"+struct.pack("<I",len(entries)));payloads=bytearray()
    for name,loops,frames in entries:
        name=name.encode("ascii")
        if len(name)>255 or b"\0" in name:raise ValueError("nome fixture")
        headers+=name.ljust(256,b"\0")+struct.pack("<II",loops,len(frames))
        for w,h,fmt,payload,raw,duration in frames:
            headers+=struct.pack("<IIIQQIQ",w,h,fmt,len(payload),raw,duration,offset)
            offset+=len(payload);payloads+=payload
    assert len(headers)+len(payloads)==offset
    return bytes(headers+payloads)
def main(packed,out):
    packed=packed.read_bytes()
    if len(packed)!=39:raise ValueError("Compressor LZO precedente non corrispondente")
    first=bgra(EDGE);second=bgra(SECOND)
    fixtures={"gui-valid.xbt":bundle([("textures/edge.png",0,[frame(first)]),("textures/stripes.png",0,[frame(packed,8,8,0x10,256)]),("textures/pulse.png",3,[frame(first,duration=75),frame(second,fmt=0x10010,duration=125)]),("textures/empty.png",0,[])]),
      "gui-invalid.xbt":bundle([("textures/short.png",0,[frame(first[:-1])]),("textures/huge.png",0,[frame(first,0xffffffff,0xffffffff)]),("textures/dxt.png",0,[frame(first,fmt=1)]),("textures/lzo-bad.png",0,[frame(packed[:-2],8,8,0x10,256)]),("textures/duration.png",0,[frame(first,duration=0xffffffff)]),("textures/loops.png",0xffffffff,[frame(first,duration=75)]),("textures/anim-bad.png",1,[frame(first,duration=75),frame(packed[:-2],8,8,0x10,256,duration=125)])]),
      "gui-wrapped.xbt":bundle([("textures/wrapped.png",0,[frame(first,raw=0x100000018)])]),
      "gui-manager.xbt":bundle([("textures/edge.png",0,[frame(first)]),("textures/pulse.gif",3,[frame(first,duration=75),frame(second,fmt=0x10010,duration=125)])])}
    out.mkdir(parents=True,exist_ok=True)
    for name,data in sorted(fixtures.items()):
        (out/name).write_bytes(data)
        print(hashlib.sha256(data).hexdigest()+"  "+name)
if __name__=="__main__":main(*(Path(x) for x in sys.argv[1:]))
