#!/usr/bin/env python3
import hashlib,struct,sys
from pathlib import Path
d=Path(sys.argv[1])
for n in ("aac.m4a","pcm.mov","pcm-be.mov"):
 b=(d/(n+".s16le")).read_bytes()
 ref=(d/("aac-ref.pcm" if n=="aac.m4a" else "input.pcm")).read_bytes()
 assert len(b)==len(ref)==15360*4
 values=struct.unpack("<"+"h"*(len(b)//2),b);expected=struct.unpack("<"+"h"*(len(ref)//2),ref)
 delta=[abs(a-b) for a,b in zip(values,expected)]
 assert max(delta)<=(1 if n=="aac.m4a" else 0)
 print("KODI_AUDIO_REFERENCE_PASS",n,"samples",len(values),"max_error",max(delta),"different",sum(x!=0 for x in delta),"sha",hashlib.sha256(b).hexdigest())
