#!/usr/bin/env python3
"""Diagnostica separata e stretta della visibilita' e glClear senza disegni."""
import re
import gui_render_oracle as core
MARK="KODI_GUI_RENDER_HIDDEN_CONTROL installed=1 changed=1 invisible=1 begin=0 draw=0 end=0 vertices=0 indices=0"
KINDS=("original","clear_before","clear_after")
REFS=((26,51,77,102),(51,102,153,204),(51,102,153,204))
def verify(log):
    lines=log.splitlines()
    markers=[line.split("[OSConsole] ",1)[1] for line in lines if "[OSConsole] KODI_GUI_RENDER_" in line]
    hidden=[i for i,m in enumerate(markers) if m.startswith("KODI_GUI_RENDER_HIDDEN_")]
    if len(markers)!=93 or hidden!=list(range(88,92)) or markers[88]!=MARK:return False
    old="\n".join(line for line in lines if "[OSConsole] KODI_GUI_RENDER_HIDDEN_" not in line)
    if not core.verify(old):return False
    actual=[]
    for marker,kind,ref in zip(markers[89:92],KINDS,REFS):
        match=re.fullmatch(rf"KODI_GUI_RENDER_HIDDEN_PIXEL kind={kind} got=(\d+),(\d+),(\d+),(\d+)",marker)
        if not match:return False
        got=tuple(map(int,match.groups()))
        if any(not 0<=a<=255 or abs(a-b)>3 for a,b in zip(got,ref)):return False
        actual.append(got)
    return actual[1]==actual[2]
def self_test():
    sample=[]
    for kind,value in core.expected():
        if kind=="pixel":
            p,x,y,c=value
            value=f"KODI_GUI_RENDER_PIXEL phase={p} xy={x},{y} got="+",".join(map(str,c))
        sample.append(value)
    sample=sample[:-1]+[MARK]+[f"KODI_GUI_RENDER_HIDDEN_PIXEL kind={k} got="+",".join(map(str,r)) for k,r in zip(KINDS,REFS)]+sample[-1:]
    def lines(markers):return "\n".join("[00] [OSConsole] "+m for m in markers)
    def use(markers):return verify(lines(markers))
    assert use(sample)
    for i,old in enumerate(sample):
        assert not use(sample[:i]+sample[i+1:])
        assert not use(sample[:i]+[old]+sample[i:])
    for old,new in (("visible=1","visible=0"),("begin=0","begin=1"),("draw=0","draw=1"),
                    ("end=0","end=1"),("vertices=0","vertices=4"),("indices=0","indices=6"),
                    ("kind=original got=26,51,77,102","kind=original got=32,255,255,255"),
                    ("kind=clear_before got=51,102,153,204","kind=clear_before got=26,51,77,102"),
                    ("kind=clear_after got=51,102,153,204","kind=clear_after got=52,102,153,204")):
        bad=list(sample);i=next(i for i,v in enumerate(bad) if old in v);bad[i]=bad[i].replace(old,new,1)
        assert not use(bad),(old,new)
    print("KODI_GUI_RENDER_HIDDEN_ORACLE_SELF_TEST_PASS markers=93 negative=195")
if __name__=="__main__":self_test()
