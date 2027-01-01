#!/usr/bin/env python3
"""Original diagnostic PCM only: silence and two isolated numerical impulses."""
import argparse,hashlib,struct,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
frames=15360;v=[0]*(frames*2)
v[2*4800]=1234;v[2*12000+1]=-2345
(a.out/"input.pcm").write_bytes(struct.pack("<"+"h"*len(v),*v))
base=["ffmpeg","-v","error","-y","-f","s16le","-ar","48000","-ac","2","-i",str(a.out/"input.pcm")]
for name,args in [
 ("aac.m4a",["-c:a","aac","-b:a","128k","-movflags","+faststart"]),
 ("pcm.mov",["-c:a","pcm_s16le","-movflags","+faststart"]),
 ("pcm-be.mov",["-c:a","pcm_s16be","-movflags","+faststart"]),
 ("wrong-rate.m4a",["-ar","44100","-c:a","aac"]),
 ("wrong-channels.m4a",["-ac","1","-c:a","aac"])]:
 subprocess.run(base+args+[str(a.out/name)],check=True)
subprocess.run(["ffmpeg","-v","error","-y","-itsoffset","0.04","-f","s16le","-ar","48000","-ac","2","-i",str(a.out/"input.pcm"),"-c:a","pcm_s16le",str(a.out/"nonzero-pts.mov")],check=True)
subprocess.run(["ffmpeg","-v","error","-y","-i",str(a.out/"aac.m4a"),"-c:a","pcm_s16le","-f","s16le",str(a.out/"aac-ref.pcm")],check=True)
for path in sorted(a.out.iterdir()):
 if path.is_file():print(path.name,len(path.read_bytes()),hashlib.sha256(path.read_bytes()).hexdigest())
