#!/usr/bin/env python3
"""Stage exact already qualified native-rate audio conversion helpers."""
from pathlib import Path
import hashlib,sys
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def stage(src,out):
    src,out=Path(src),Path(out);out.mkdir(parents=True,exist_ok=True)
    raw=(src/'finite_audio.cpp').read_bytes()
    if blob(raw)!='f8feaf4b2100434d18e2f49191a36a7bc960fdb6':raise ValueError('Audio implementation pin')
    hdr=(src/'finite_audio.hpp').read_bytes()
    if blob(hdr)!='beb88788a44cb774025d007dbb0c2f943aadc1f1':raise ValueError('Audio interface pin')
    s=raw.decode()
    if s.count('struct Input {')!=1 or s.count('struct Resources {')!=1 or s.count('bool stereo(')!=1 or s.count('bool receive(Resources&')!=1:raise ValueError('Exact helper boundaries')
    io=s[s.index('struct Input {'):s.index('struct Resources {')]
    append=s[s.index('bool stereo('):s.index('bool receive(Resources&')]
    (out/'audio_io.inc').write_text(io)
    (out/'audio_append.inc').write_text(append)
    (out/'finite_audio.hpp').write_bytes(hdr)
    print('KODI_MIXED_AUDIO_SOURCE_STAGE_PASS',hashlib.sha256(raw).hexdigest(),hashlib.sha256(io.encode()).hexdigest(),hashlib.sha256(append.encode()).hexdigest())
if __name__=='__main__':stage(*sys.argv[1:])
