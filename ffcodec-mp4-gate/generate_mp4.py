#!/usr/bin/env python3
"""MP4 locale originale, deterministico: solo gli 8 frame della fixture AnnexB."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import zlib

ROOT=Path(__file__).resolve().parents[1]
TIMESCALE=90000
TICKS=3600
FRAMES=8
WIDTH,HEIGHT=96,48
ORACLE=[
 (0x2f363f3a,0x3d5fa1e3,0x22439648),
 (0x102573f0,0xd316c2e2,0xb144c407),
 (0xfb49a407,0x62e49376,0x362b0468),
 (0x4928363f,0x8fd948ca,0xa74cff5f),
 (0xbfa067d9,0x174a3cb5,0x066219e4),
 (0x84612307,0x76e5c85b,0x68aec7e2),
 (0x8b721252,0xe7d1e699,0xdc83a9bf),
 (0xdb0b7f3d,0x2ab1dd0e,0x790bfd51),
]
def u32(*v):return struct.pack(">"+"I"*len(v),*v)
def u16(*v):return struct.pack(">"+"H"*len(v),*v)
def box(name,payload):return u32(8+len(payload))+name.encode("ascii")+payload
def full(name,payload,flags=0):return box(name,u32(flags)+payload)

def extract(src):
    raw=src.split("static const uint8_t fixture_h264[] = {",1)[1].split("};",1)[0]
    data=bytes(int(v,16) for v in re.findall(r"0x([0-9a-f]{2})",raw))
    assert hashlib.sha256(data).hexdigest()=="abe20dafd6694a54aa022a5098243f7c166adefaa683cc41e157fb7c0257fae9"
    matches=list(re.finditer(rb"\x00\x00(?:\x00)?\x01",data))
    nals=[data[m.end():matches[i+1].start() if i+1<len(matches) else len(data)]
          for i,m in enumerate(matches)]
    assert [n[0]&31 for n in nals]==[9,7,8,5]*FRAMES
    sps,pps=nals[1:3]
    assert all(nals[i*4+1]==sps and nals[i*4+2]==pps for i in range(FRAMES))
    avcc=bytes([1,sps[1],sps[2],sps[3],255,225])+u16(len(sps))+sps+b"\x01"+u16(len(pps))+pps
    samples=[u32(len(nals[i*4]))+nals[i*4]+u32(len(nals[i*4+3]))+nals[i*4+3] for i in range(FRAMES)]
    assert len(avcc)==37
    assert [len(x) for x in samples]==[386,880,1043,1235,1268,1373,1500,1641]
    return avcc,samples

def build_mp4(avcc,samples):
    matrix=u32(0x10000,0,0,0,0x10000,0,0,0,0x40000000)
    duration=FRAMES*TICKS
    mvhd=full("mvhd",u32(0,0,TIMESCALE,duration,0x10000)+u16(0x100,0)+bytes(8)+matrix+bytes(24)+u32(2))
    tkhd=full("tkhd",u32(0,0,1,0,duration)+bytes(8)+u16(0,0,0,0)+matrix+u32(WIDTH<<16,HEIGHT<<16),7)
    mdhd=full("mdhd",u32(0,0,TIMESCALE,duration)+u16(0x55c4,0))
    hdlr=full("hdlr",u32(0)+b"vide"+bytes(12)+b"Synthetic video\x00")
    vmhd=full("vmhd",u16(0,0,0,0),1)
    dinf=box("dinf",full("dref",u32(1)+full("url ",b"",1)))
    visual=bytes(6)+u16(1)+u16(0,0)+bytes(12)+u16(WIDTH,HEIGHT)+u32(0x480000,0x480000,0)+u16(1)+bytes(32)+u16(24,0xffff)
    assert len(visual)==78
    avc1=box("avc1",visual+box("avcC",avcc))
    stsd=full("stsd",u32(1)+avc1)
    stts=full("stts",u32(1,FRAMES,TICKS))
    stsc=full("stsc",u32(1,1,FRAMES,1))
    stsz=full("stsz",u32(0,FRAMES)+u32(*(len(x) for x in samples)))
    stss=full("stss",u32(FRAMES,*range(1,FRAMES+1)))
    def moov(chunk_pos):
        stco=full("stco",u32(1,chunk_pos))
        stbl=box("stbl",stsd+stts+stsc+stsz+stco+stss)
        minf=box("minf",vmhd+dinf+stbl)
        mdia=box("mdia",mdhd+hdlr+minf)
        return box("moov",mvhd+box("trak",tkhd+mdia))
    ftyp=box("ftyp",b"isom"+u32(512)+b"isomiso2avc1mp41")
    p=len(ftyp)+len(moov(0))+8
    return ftyp+moov(p)+box("mdat",b"".join(samples))

def verify_host(data,samples):
    info=json.loads(subprocess.run(["ffprobe","-v","error","-show_streams","-show_packets","-of","json","-i","pipe:0"],input=data,stdout=subprocess.PIPE,check=True).stdout)
    stream=info["streams"][0]
    assert len(info["streams"])==1 and stream["codec_name"]=="h264" and stream["width"]==WIDTH and stream["height"]==HEIGHT
    assert stream["time_base"]=="1/90000" and int(stream["extradata_size"])==37
    assert len(info["packets"])==FRAMES
    for i,pkt in enumerate(info["packets"]):
        assert int(pkt["pts"])==int(pkt["dts"])==i*TICKS
        assert int(pkt["duration"])==TICKS and int(pkt["size"])==len(samples[i])
        assert pkt["flags"].startswith("K")
    raw=subprocess.run(["ffmpeg","-v","error","-i","pipe:0","-map","0:v:0","-pix_fmt","yuv420p","-f","rawvideo","pipe:1"],input=data,stdout=subprocess.PIPE,check=True).stdout
    y=WIDTH*HEIGHT;uv=y//4;stride=y+2*uv
    assert len(raw)==FRAMES*stride
    for i in range(FRAMES):
        f=raw[i*stride:(i+1)*stride]
        assert tuple(zlib.crc32(x) for x in (f[:y],f[y:y+uv],f[y+uv:]))==ORACLE[i]
    print("KODI_WIIU_MP4_HOST_FFPROBE_PASS packets=8 timebase=1/90000 crc=8")

def render(data,samples):
    sha=hashlib.sha256(data).hexdigest()
    lines=["/* Generato da generate_mp4.py: MP4 originale, senza audio.",
           f" * SHA256: {sha}"," */","#ifndef KODI_WIIU_MP4_FIXTURE_H","#define KODI_WIIU_MP4_FIXTURE_H","#include <stdint.h>",
           "static const uint8_t fixture_mp4[]={"]
    for i in range(0,len(data),16):
        lines.append("    "+", ".join(f"0x{x:02x}" for x in data[i:i+16])+",")
    lines.extend(["};","static const unsigned mp4_sample_sizes[]={"+",".join(str(len(s)) for s in samples)+"};","#endif",""])
    return "\n".join(lines)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--verify-host",action="store_true")
    args=parser.parse_args()
    avcc,samples=extract((ROOT/"ffmpeg-gate/source/fixture_h264.h").read_text())
    data=build_mp4(avcc,samples)
    output=ROOT/"ffcodec-mp4-gate/source/fixture_mp4.h"
    content=render(data,samples)
    if args.check:
        assert output.read_text()==content
    else:
        output.write_text(content)
    if args.verify_host:verify_host(data,samples)
    print(f"KODI_WIIU_MP4_FIXTURE_PASS bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()}")

if __name__=="__main__":
    main()
