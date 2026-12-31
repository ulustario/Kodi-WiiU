#!/usr/bin/env python3
"""Oracolo pixel indipendente tramite FFmpeg host. Non è verifica target."""
import argparse
import subprocess
W,H=32,24
def sample(p,x,y,c=False):
    return (37+p*71 if c else 17+p*53+x*3+y*7)&255
def plane(p,w,h,fn):
    return bytes(fn(p,x,y) for y in range(h) for x in range(w))
def planar(w,h,fn):
    return b"".join(plane(p,w>>(p!=0),h>>(p!=0),fn) for p in range(3))
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--ffmpeg",default="ffmpeg")
    args=parser.parse_args()
    def run(data,vf,fmt="yuv420p"):
        cmd=[args.ffmpeg,"-v","error","-f","rawvideo","-pixel_format","yuv420p",
             "-video_size","32x24","-framerate","25","-i","pipe:0","-vf",vf,
             "-pix_fmt",fmt,"-f","rawvideo","pipe:1"]
        return subprocess.run(cmd,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout
    src=planar(W,H,sample)
    const=planar(W,H,lambda p,x,y:sample(p,x,y,True))
    assert run(src,"vflip,hflip")==planar(W,H,lambda p,x,y:sample(p,(W>>(p!=0))-1-x,(H>>(p!=0))-1-y))
    assert run(src,"transpose=1")==planar(H,W,lambda p,x,y:sample(p,y,(H>>(p!=0))-1-x))
    nv12=plane(0,W,H,sample)+bytes(sample(1+(x%2),x//2,y) for y in range(H//2) for x in range(W))
    assert run(src,"format=pix_fmts=nv12","nv12")==nv12
    assert run(const,"scale=16:12:flags=neighbor")==planar(16,12,lambda p,x,y:sample(p,x,y,True))
    assert run(const*3,"setfield=tff,bwdif=0:-1:1")==const*3
    print("KODI_WIIU_FILTER_HOST_PIXEL_ORACLE_PASS (non prova target)")
if __name__=="__main__":
    main()
