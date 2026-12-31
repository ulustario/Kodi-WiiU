#!/usr/bin/env python3
"""Oracolo indipendente per il nuovo percorso CGUITexture::Render reale."""
import re
CELLS=((255,32,32,255),(64,255,32,255),(32,64,255,255),
       (255,255,64,255),(32,255,255,255),(255,64,255,255),
       (128,64,32,255),(64,128,255,255),(192,192,192,255))
BG=(26,51,77,102)
ALPHA=((109,33,42,179),(37,90,42,179),(25,42,70,179),
       (109,90,46,179),(25,90,70,179),(109,42,70,179),
       (61,42,42,179),(37,58,70,179),(85,74,62,179))
QUADS=(9,8,6,9,1,1,9,9)
MODES=(2,2,2,2,2,2,1,2)
COLORS=(CELLS,CELLS[:4]+(BG,)+CELLS[5:],
        (BG,CELLS[1],CELLS[2],BG,CELLS[4],CELLS[5],BG,CELLS[7],CELLS[8]),
        (CELLS[0],CELLS[3],CELLS[6],CELLS[1],CELLS[4],CELLS[7],CELLS[2],CELLS[5],CELLS[8]),
        CELLS,CELLS,ALPHA,CELLS)
XY=(((4,16,27),(4,16,27)),)*4+(((11,16,20),(11,16,20)),
     ((5,16,26),(10,16,21)),((4,16,27),(4,16,27)),((5,16,27),(5,16,27)))
FINAL="KODI_GUI_RENDER_PASS hidden=1 border_clamp=1 aspect_pixels=1 map_released=1 deferred=1 flushed=1 freed=1"
def expected():
    outside=((1,1),(1,1),(1,1),(1,1),(5,16),(16,5),(1,1),(4,4))
    for phase in range(8):
        yield ("phase",f"KODI_GUI_RENDER_PHASE phase={phase} mode={MODES[phase]} vertices={QUADS[phase]*4} indices={QUADS[phase]*6} exact=1 rect=1 clip=1")
        xs,ys=XY[phase]
        for x,y,c in [(x,y,COLORS[phase][3*j+i]) for j,y in enumerate(ys) for i,x in enumerate(xs)]+[(outside[phase][0],outside[phase][1],BG)]:
            yield ("pixel",(phase,x,y,c))
    yield ("final",FINAL)
def verify(log):
    # Solo guest OSConsole (non messaggi host o summary). Ordine e unicita'.
    lines=[line.split("[OSConsole] ",1)[1] for line in log.splitlines()
           if "[OSConsole] KODI_GUI_RENDER_" in line]
    want=list(expected())
    if len(lines)!=len(want):return False
    for line,(kind,value) in zip(lines,want):
        if kind!="pixel":
            if line!=value:return False
        else:
            phase,x,y,c=value
            pattern=rf"KODI_GUI_RENDER_PIXEL phase={phase} xy={x},{y} got=(\d+),(\d+),(\d+),(\d+)"
            match=re.fullmatch(pattern,line)
            if not match:return False
            actual=tuple(map(int,match.groups()))
            if any(not 0<=a<=255 or abs(a-b)>3 for a,b in zip(actual,c)):return False
    return True
def self_test():
    lines=[]
    for kind,value in expected():
        if kind=="pixel":
            p,x,y,c=value
            value=f"KODI_GUI_RENDER_PIXEL phase={p} xy={x},{y} got="+",".join(map(str,c))
        lines.append("[00:00:00.000] [OSConsole] "+value)
    def use(ls):return verify("\n".join(ls))
    assert len(lines)==89 and use(lines)
    for i,old in enumerate(lines):
        assert not use(lines[:i]+lines[i+1:]),"marker assente"
        assert not use(lines[:i]+[old]+lines[i:]),"duplicato"
    for old,new in (("vertices=36","vertices=35"),("indices=54","indices=52"),("clip=1","clip=0"),
                    ("rect=1","rect=0"),("mode=2","mode=1"),("exact=1","exact=0"),
                    ("xy=4,4","xy=4,5"),("got=255,32,32,255","got=0,32,32,255"),
                    ("got=255,32,32,255","got=256,32,32,255"),("flushed=1","flushed=0"),
                    ("[OSConsole]","[HostConsole]")):
        bad=list(lines)
        i=next(i for i,line in enumerate(bad) if old in line)
        bad[i]=bad[i].replace(old,new,1)
        assert not use(bad),(old,new)
    print("KODI_GUI_RENDER_ORACLE_SELF_TEST_PASS markers=89 negative=189")
if __name__=="__main__":self_test()
