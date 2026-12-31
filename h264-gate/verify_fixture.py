#!/usr/bin/env python3
"""Verifica identità fixture originale e confini AU, senza decodifica."""
import hashlib
from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]
src=(root/"ffmpeg-gate/source/fixture_h264.h").read_text()
raw=src.split("static const uint8_t fixture_h264[] = {",1)[1].split("};",1)[0]
data=bytes(int(v,16) for v in re.findall(r"0x([0-9a-f]{2})",raw))
assert hashlib.sha256(data).hexdigest()=="abe20dafd6694a54aa022a5098243f7c166adefaa683cc41e157fb7c0257fae9"
units=[]
for m in re.finditer(rb"\x00\x00(?:\x00)?\x01",data):
    units.append((m.start(),m.end(),data[m.end()]&31))
assert [n[2] for n in units]==[9,7,8,5]*8
offsets=[n[0] for n in units if n[2]==9]+[len(data)]
source=(root/"h264-gate/source/main.c").read_text()
decl=source.split("static const size_t au_offset[]={",1)[1].split("};",1)[0]
assert [int(x) for x in decl.split(",")]==offsets
assert max(b-a for a,b in zip(offsets,offsets[1:]))<=1792
for _,end,typ in units:
    if typ==7:
        assert data[end+1]==66 and data[end+3]==10
# L'SPS termina prima del prefisso PPS; Cemu richiede la fine esatta dell'EBSP.
sps,pps=units[1:3]
assert sps==(6,10,7) and pps==(31,35,8)
assert data[sps[1]+1:pps[0]][-1]==0x80
print("KODI_WIIU_H264_FIXTURE_HOST_PASS AU=8 profile=66 level=10 SPS=6:31")
