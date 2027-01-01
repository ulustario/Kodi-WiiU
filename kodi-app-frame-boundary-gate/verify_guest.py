#!/usr/bin/env python3
"""Strict offscreen boundary-only oracle. No audio/timing or visible video proof."""
import argparse,re
from pathlib import Path
CRCS=('2f363f3a,3d5fa1e3,22439648','102573f0,d316c2e2,b144c407','fb49a407,62e49376,362b0468','4928363f,8fd948ca,a74cff5f','bfa067d9,174a3cb5,066219e4','84612307,76e5c85b,68aec7e2','8b721252,e7d1e699,dc83a9bf','db0b7f3d,2ab1dd0e,790bfd51')
PASS='KODI_AVBOUNDARY_PASS rc=0 (offscreen frame boundary only; no audio or timing claim)'
def verify(log):
    if 'KODI_WIIU_AX_PCM_READY' in log or 'CEMU_PPC_TRAP_TAKEN' in log:raise ValueError('unexpected audio/trap')
    rows=iter(re.findall(r'KODI_AVBOUNDARY_[^\r\n]*',log))
    def match(expr):
        line=next(rows,'');m=re.fullmatch(expr,line)
        if not m:raise ValueError('marker mismatch '+line)
        return m
    m=match(r'KODI_AVBOUNDARY_MENU session=0 samples=6 max_error=(\d+) mirror=1')
    if int(m[1])>3:raise ValueError('menu pixel mismatch')
    m=match(r'KODI_AVBOUNDARY_START surfaces=1 texture=(\d+) logical=854x480 offscreen=1 audio=0');tex=int(m[1])
    if not tex:raise ValueError('empty texture')
    match('KODI_AVBOUNDARY_TOUCH session=1 play=1 real_route=1')
    for i,crc in enumerate(CRCS):
        match(fr'KODI_AVBOUNDARY_STATE session=1 index={i} phase=before program=0 vao=\d+ fbo=0 gl=0')
        match(f'KODI_AVBOUNDARY_STATE session=1 index={i} phase=after program=0 vao=0 fbo=0 gl=0')
        match(f'KODI_AVBOUNDARY_READBACK_RESTORE session=1 index={i} draw=0 read=0 gl=0')
        m=match(fr'KODI_AVBOUNDARY_PIXELS session=1 index={i} pixels=409920 max_error=(\d+) texture={tex}')
        if int(m[1])>3:raise ValueError('pixel mismatch')
        match(f'KODI_AVBOUNDARY_PREBUFFER session=1 index={i} pts={i*40000} crc={crc}')
        match(f'KODI_AVBOUNDARY_BOUNDARY index={i} rc=0 gl=0 video_mirror=0')
    match('KODI_AVBOUNDARY_DECODE session=1 ok=1 decoded=8 rendered=8 retained=1 released=1')
    match('KODI_AVBOUNDARY_TEARDOWN clean=1');match(re.escape(PASS))
    if list(rows) or log.count('coreinit.exit(0)')!=1 or log.index('coreinit.exit(0)')<log.index(PASS):raise ValueError('count/exit mismatch')
    return 409920*8
def selftest():
    rows=['KODI_AVBOUNDARY_MENU session=0 samples=6 max_error=0 mirror=1','KODI_AVBOUNDARY_START surfaces=1 texture=19 logical=854x480 offscreen=1 audio=0','KODI_AVBOUNDARY_TOUCH session=1 play=1 real_route=1']
    for i,crc in enumerate(CRCS):
        rows.extend([f'KODI_AVBOUNDARY_STATE session=1 index={i} phase=before program=0 vao=0 fbo=0 gl=0',f'KODI_AVBOUNDARY_STATE session=1 index={i} phase=after program=0 vao=0 fbo=0 gl=0',f'KODI_AVBOUNDARY_READBACK_RESTORE session=1 index={i} draw=0 read=0 gl=0',f'KODI_AVBOUNDARY_PIXELS session=1 index={i} pixels=409920 max_error=3 texture=19',f'KODI_AVBOUNDARY_PREBUFFER session=1 index={i} pts={i*40000} crc={crc}',f'KODI_AVBOUNDARY_BOUNDARY index={i} rc=0 gl=0 video_mirror=0'])
    rows.extend(['KODI_AVBOUNDARY_DECODE session=1 ok=1 decoded=8 rendered=8 retained=1 released=1','KODI_AVBOUNDARY_TEARDOWN clean=1',PASS,'coreinit.exit(0)'])
    log='\n'.join(rows);assert verify(log)==3279360
    variants=['\n'.join(rows[:i]+rows[i+1:]) for i in range(len(rows))]
    variants.extend(log.replace(a,b,1) for a,b in [('max_error=3','max_error=4'),('pts=40000','pts=0'),('video_mirror=0','video_mirror=1'),('rc=0 gl=0','rc=1 gl=0'),('audio=0','audio=1'),('fbo=0','fbo=1'),('retained=1','retained=0')])
    for changed in variants:
        try:verify(changed)
        except ValueError:continue
        raise AssertionError('false pass')
    print('KODI_AVBOUNDARY_ORACLE_SELFTEST_PASS')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--selftest',action='store_true');p.add_argument('--log',type=Path);a=p.parse_args()
    if a.selftest:selftest()
    if a.log:print('KODI_AVBOUNDARY_ORACLE_PASS pixels='+str(verify(a.log.read_text())))
