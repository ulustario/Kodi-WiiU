#!/usr/bin/env python3
"""Oracolo indipendente dei texel di padding di due righe distinte."""
import re
CPU="KODI_TEXTURE_EDGE_CPU width=16 height=2 pitch=64 aligned=1 padding=1 source_unchanged=1"
FINAL="KODI_TEXTURE_EDGE_PASS retained=1 released=1 reused=1 deferred=1 flushed=1 freed=1"
SAMPLES=((8,8,(220,90,30,255)),(16,8,(220,90,30,255)),(24,8,(220,90,30,255)),
         (8,24,(30,180,210,255)),(16,24,(30,180,210,255)),(24,24,(30,180,210,255)),
         (1,1,(0,255,0,255)),(30,30,(26,51,77,102)))
def verify(log):
    rows=[l.split("[OSConsole] ",1)[1] for l in log.splitlines() if "[OSConsole] KODI_TEXTURE_EDGE_" in l]
    if len(rows)!=10 or rows[0]!=CPU or rows[-1]!=FINAL:return False
    for row,(x,y,expected) in zip(rows[1:-1],SAMPLES):
        m=re.fullmatch(rf"KODI_TEXTURE_EDGE_PIXEL xy={x},{y} got=(\d+),(\d+),(\d+),(\d+)",row)
        if not m:return False
        actual=tuple(map(int,m.groups()))
        if any(not 0<=a<=255 or abs(a-b)>3 for a,b in zip(actual,expected)):return False
    return True
def self_test():
    sample=[CPU]+[f"KODI_TEXTURE_EDGE_PIXEL xy={x},{y} got="+",".join(map(str,c)) for x,y,c in SAMPLES]+[FINAL]
    def use(s):return verify("\n".join("[OSConsole] "+l for l in s))
    assert use(sample)
    for i in range(len(sample)):
        assert not use(sample[:i]+sample[i+1:])
        assert not use(sample[:i]+sample[i:i+1]+sample[i:])
    for old,new in (("padding=1","padding=0"),("pitch=64","pitch=16"),("got=30,180,210,255","got=220,90,30,255"),("flushed=1","flushed=0")):
        bad=list(sample);i=next(i for i,v in enumerate(bad) if old in v);bad[i]=bad[i].replace(old,new,1);assert not use(bad)
    assert not verify("\n".join(sample))
    print("KODI_TEXTURE_EDGE_ORACLE_SELF_TEST_PASS markers=10 negative=25")
if __name__=="__main__":self_test()
