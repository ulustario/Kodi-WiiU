#!/usr/bin/env python3
"""Oracolo indipendente dei quattro frame XBT e lifecycle reali."""
import re
def chk(n):return "KODI_LOCAL_BUNDLE_CHECK "+n+" PASS"
def expected():
    rows=[("exact","KODI_LOCAL_BUNDLE_START provider=actual_GX2GL_XBT_LZO")]
    def check(*names):rows.extend(("exact",chk(n)) for n in names)
    check("shaders","not_open","theme_rejected","scheme_rejected","open_valid","shared_owner")
    a=((220,90,30,255),(30,180,210,255))
    b=((90,12,78,255),(210,30,180,255))
    stripe=((255,0,0,255),(0,255,0,255),(0,0,255,255),(255,255,255,255))
    pos=((8,8),(16,8),(24,8),(8,24),(16,24),(24,24),(1,1),(30,30))
    for phase in range(4):
        if phase==0:check("raw_metadata")
        elif phase==1:check("packed_metadata")
        elif phase==2:check("animation_metadata")
        w,h=(8,8) if phase==1 else (3,2)
        rows.append(("exact",f"KODI_LOCAL_BUNDLE_LAYOUT phase={phase} width={w} height={h} physical=16,{h} pitch=64 alpha={int(phase!=3)} padding=1"))
        if phase==1:roi=[(x,16,stripe[i%4]) for i,x in enumerate((5,8,11,14,17,20,23,26))]
        else:
            c=b if phase==3 else a
            roi=[(x,y,c[i//3] if i<6 else ((0,255,0,255) if i==6 else (26,51,77,102))) for i,(x,y) in enumerate(pos)]
        rows.extend(("pixel",(phase,x,y,c)) for x,y,c in roi)
        rows.append(("exact",f"KODI_LOCAL_BUNDLE_UPLOAD phase={phase} retained=1 released=1 roi=1"))
        prefix=("raw","packed","animation0","animation1")[phase]
        check(prefix+"_gpu",prefix+"_release")
    check("missing_empty","close_retained","open_invalid","reject_short","reject_huge","reject_dxt","reject_duration","reject_lzo-bad","reject_loops","reject_anim_bad","reject_wrapped","reopen","new_owner","recover_pixels","close_new_owner","close_all","shader_cleanup")
    rows.extend([("exact","KODI_LOCAL_BUNDLE_RESULT checks=34 failure=0"),("exact","KODI_LOCAL_BUNDLE_PASS")])
    return rows
def verify(log):
    actual=[l.split("[OSConsole] ",1)[1] for l in log.splitlines() if "[OSConsole] KODI_LOCAL_BUNDLE_" in l]
    want=expected()
    if len(actual)!=77 or len(want)!=77:return False
    for line,(kind,ref) in zip(actual,want):
        if kind=="exact":
            if line!=ref:return False
        else:
            p,x,y,c=ref
            m=re.fullmatch(rf"KODI_LOCAL_BUNDLE_PIXEL phase={p} xy={x},{y} got=(\d+),(\d+),(\d+),(\d+)",line)
            if not m or any(not 0<=a<=255 or abs(a-b)>3 for a,b in zip(map(int,m.groups()),c)):return False
    return True
def self_test():
    sample=[]
    for kind,ref in expected():
        if kind=="exact":sample.append(ref)
        else:
            phase,x,y,c=ref
            sample.append(f"KODI_LOCAL_BUNDLE_PIXEL phase={phase} xy={x},{y} got="+",".join(map(str,c)))
    def use(rows):return verify("\n".join("[OSConsole] "+row for row in rows))
    assert use(sample)
    for i in range(len(sample)):assert not use(sample[:i]+sample[i+1:]) and not use(sample[:i]+sample[i:i+1]+sample[i:])
    wrong=list(sample);i=next(i for i,v in enumerate(wrong) if "got=220,90,30,255" in v);wrong[i]=wrong[i].replace("220,90,30,255","0,0,0,0");assert not use(wrong)
    wrong=list(sample);i=next(i for i,v in enumerate(wrong) if "padding=1" in v);wrong[i]=wrong[i].replace("padding=1","padding=0");assert not use(wrong)
    print("KODI_LOCAL_BUNDLE_ORACLE_SELF_TEST_PASS markers=77 roi=32 negative=156")
if __name__=="__main__":self_test()
