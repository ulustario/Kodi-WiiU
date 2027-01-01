#!/usr/bin/env python3
"""Oracolo del vero RPX AX: no inferenza da timeout o callback soltanto."""
import argparse,re
from pathlib import Path
PREFIX="KODI_WIIU_AX_PCM_"
EXIT="The title terminated the process by calling coreinit.exit(0)"
READY=re.compile(PREFIX+r"READY rate=48000 quantum=(\d+) frames=48000 voices=2 src=none tv=1 drc=1 loop=0 left=3aa3a69b right=c9fd11aa")
PROGRESS=re.compile(PREFIX+r"PROGRESS consumed=(\d+) left=(\d+) right=(\d+) callbacks=(\d+) clock_us=(\d+) delay=(\d+)")
DRAIN=re.compile(PREFIX+r"DRAIN frames=48000 consumed=48000 left=47999 right=47999 callbacks=(\d+) updates=(\d+) clock_us=1000000 delay=0")
CLEAN=PREFIX+"CLEANUP closed=1 aborted=0 drained=1"
PASS=PREFIX+"PASS rc=0 (not physical audio or Kodi AE proof)"
def verify(log):
    lines=log.splitlines()
    markers=[x.split("[OSConsole] ",1)[1].strip() for x in lines if "[OSConsole] "+PREFIX in x]
    if len(markers)!=5 or markers[-2:]!=[CLEAN,PASS]:raise ValueError("wrong guest AX marker sequence")
    a,b,c=READY.fullmatch(markers[0]),PROGRESS.fullmatch(markers[1]),DRAIN.fullmatch(markers[2])
    if not(a and b and c):raise ValueError("invalid guest fields")
    quantum=int(a[1]);consumed,left,right,callbacks,time,delay=map(int,b.groups());final_cb,updates=map(int,c.groups())
    if not (0<quantum<=1024 and consumed==min(left,right) and 0<consumed<48000 and max(left,right)<48000
            and abs(left-right)<=2*quantum and 0<callbacks<=final_cb and updates>3
            and time==consumed*1000000//48000 and delay==48000-consumed):
        raise ValueError("invalid actual playhead")
    exits=[i for i,x in enumerate(lines) if "The title terminated the process by calling coreinit.exit(" in x]
    pass_rows=[i for i,x in enumerate(lines) if "[OSConsole] "+PASS in x]
    if len(exits)!=1 or len(pass_rows)!=1 or exits[0]<=pass_rows[0] or EXIT not in lines[exits[0]]:
        raise ValueError("actual guest exit missing/incorrect")
    if any(re.search(r"unimplemented HLE|unsupported HLE|PPC trap|Exception\s+0x|DSI exception",x,re.I) for x in lines):
        raise ValueError("guest trap or unsupported HLE")
    return quantum,consumed,final_cb,updates
def selftest():
    valid=[PREFIX+"READY rate=48000 quantum=144 frames=48000 voices=2 src=none tv=1 drc=1 loop=0 left=3aa3a69b right=c9fd11aa",
           PREFIX+"PROGRESS consumed=144 left=144 right=144 callbacks=4 clock_us=3000 delay=47856",
           PREFIX+"DRAIN frames=48000 consumed=48000 left=47999 right=47999 callbacks=337 updates=100 clock_us=1000000 delay=0",CLEAN,PASS]
    aslog=lambda rows,exitline=EXIT:"\n".join("[12:00:00] [OSConsole] "+r for r in rows)+"\n"+exitline
    assert verify(aslog(valid))==(144,144,337,100)
    for bad in (aslog(valid[:-1]),aslog(valid+[PASS]),aslog(valid,""),aslog(valid,EXIT.replace("(0)","(1)")),
                aslog(valid).replace("quantum=144","quantum=0"),aslog(valid).replace("src=none","src=linear"),
                aslog(valid).replace("left=3aa3a69b","left=00000000"),aslog(valid).replace("consumed=144","consumed=145"),
                aslog(valid).replace("clock_us=3000","clock_us=0"),aslog(valid).replace("updates=100","updates=0"),
                aslog(valid).replace("right=47999","right=0"),aslog(valid).replace("aborted=0","aborted=1"),
                aslog(valid)+"\nPPC trap"):
        try:verify(bad)
        except ValueError:continue
        raise AssertionError("incorrect AX guest accepted")
    print("KODI_WIIU_AX_PCM_ORACLE_SELFTEST PASS")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--selftest",action="store_true");p.add_argument("--log",type=Path);a=p.parse_args()
    if a.selftest:selftest()
    else:
        if not a.log:p.error("actual OSConsole guest log required")
        print("KODI_WIIU_AX_PCM_ORACLE PASS",verify(a.log.read_text(errors="replace")))
