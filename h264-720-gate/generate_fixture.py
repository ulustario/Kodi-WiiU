#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
# Original synthetic YUV geometry, no external media.
import argparse,subprocess,hashlib,sys
W,H=1280,720
raw=bytearray()
for n in range(8):
 for w,h,kind in ((W,H,0),(W//2,H//2,1),(W//2,H//2,2)):
  for y in range(h):
   # Original synthetic geometry; color ranges distinct per frame, motion grid.
   row=bytearray()
   for x in range(w):
    b=((x//(w//4))+2*(y//(h//2))+n)%4
    vals=((32,80,144,208),(62,104,151,192),(190,144,100,54))[kind]
    v=vals[b]
    if (n*48//(1 if kind==0 else 2))<=x<(n*48+128)//(1 if kind==0 else 2) and (y>=h//3 and y<h//3+h//4):v=(224,85,170)[kind]
    row.append(v)
   raw.extend(row)
args=['ffmpeg','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','yuv420p','-s','1280x720','-r','30','-i','pipe:0','-frames:v','8','-an','-c:v','libx264','-preset','ultrafast','-tune','zerolatency','-profile:v','baseline','-level:v','3.1','-qp','18','-x264-params','keyint=1:min-keyint=1:scenecut=0:aud=1:repeat-headers=1:threads=1:slices=1','-f','h264','pipe:1']
enc=subprocess.check_output(args,input=raw)
p=argparse.ArgumentParser();p.add_argument("--out",required=True);a=p.parse_args()
with open(a.out,"wb") as file:file.write(enc)
print("generated",len(enc),hashlib.sha256(enc).hexdigest())
# Encoder versions can differ; frozen published bytes are the input to the native gate.
