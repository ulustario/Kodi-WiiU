#!/usr/bin/env python3
"""Strict mixed demux native decode oracle; no playback, real-time or physical claim."""
import argparse,re
from pathlib import Path
CRCS=('2f363f3a,3d5fa1e3,22439648','102573f0,d316c2e2,b144c407','fb49a407,62e49376,362b0468','4928363f,8fd948ca,a74cff5f','bfa067d9,174a3cb5,066219e4','84612307,76e5c85b,68aec7e2','8b721252,e7d1e699,dc83a9bf','db0b7f3d,2ab1dd0e,790bfd51')
NEG=('rate','channels','pts','video_only','audio_only','extra_stream','short_audio','truncated')
def terminal(native):return f'KODI_MIXED_PASS rc=0 native={int(native)} (decode only; no physical AV sync)'
def verify(log,native):
    if 'KODI_WIIU_AX_PCM_READY' in log or 'CEMU_PPC_TRAP_TAKEN' in log:raise ValueError('unexpected audio/trap')
    rows=iter(re.findall(r'KODI_MIXED_[^\r\n]*',log))
    def match(expr):
        line=next(rows,'');m=re.fullmatch(expr,line)
        if not m:raise ValueError('marker mismatch '+line)
        return m
    match(re.escape('KODI_MIXED_START avcodec=60.3.100 avformat=60.3.100 rate=48000 resample=0'))
    for c in ('aac','pcm_le','pcm_be'):
        for i,crc in enumerate(CRCS):
            match(f'KODI_MIXED_VIDEO codec={c} index={i} pts={i*40000} duration=40000 crc={crc} owned=1')
        n=16 if c=='aac' else 15
        m=match(fr'KODI_MIXED_AUDIO codec={c} rate=48000 channels=2 frames=15360 packets={n} blocks=15 first=0 end=15360 errors=0 max_error=(\d+) different=(\d+) peak=(\d+),(\d+) pos=4800,12000 nonzero=(\d+),(\d+) owned=1')
        err,diff,l,r,nl,nr=map(int,m.groups())
        if c=='aac':
            if not (err<=1 and 0<=diff<=30720 and ((diff==0)==(err==0)) and 917<=l<=919 and 1751<=r<=1753 and nl>0 and nr>0 and nl<=15360 and nr<=15360):raise ValueError('AAC reference mismatch')
            if err==0 and (nl,nr)!=(242,361):raise ValueError('Exact AAC nonzero mismatch')
        elif (err,diff,l,r,nl,nr)!=(0,0,1234,2345,1,1):raise ValueError('PCM mismatch')
        match(f'KODI_MIXED_DEMUX codec={c} formats=1 video_packets=8 audio_packets={n} switches={n} video_drain=1 audio_drain=1 held=1 released=1')
    for name in NEG:match(f'KODI_MIXED_NEGATIVE name={name} rejected=1 clear=1')
    match('KODI_MIXED_INVALID null=1 length=1');match(re.escape(terminal(native)))
    if list(rows):raise ValueError('extra markers')
    if native and (log.count('coreinit.exit(0)')!=1 or log.index('coreinit.exit(0)')<log.index(terminal(True))):raise ValueError('native exit mismatch')
    return 24*6912,3*30720
def selftest():
    rows=['KODI_MIXED_START avcodec=60.3.100 avformat=60.3.100 rate=48000 resample=0']
    for c in ('aac','pcm_le','pcm_be'):
        for i,crc in enumerate(CRCS):rows.append(f'KODI_MIXED_VIDEO codec={c} index={i} pts={i*40000} duration=40000 crc={crc} owned=1')
        n=16 if c=='aac' else 15;peak='918,1752' if c=='aac' else '1234,2345';nonzero='242,361' if c=='aac' else '1,1'
        rows.append(f'KODI_MIXED_AUDIO codec={c} rate=48000 channels=2 frames=15360 packets={n} blocks=15 first=0 end=15360 errors=0 max_error=0 different=0 peak={peak} pos=4800,12000 nonzero={nonzero} owned=1')
        rows.append(f'KODI_MIXED_DEMUX codec={c} formats=1 video_packets=8 audio_packets={n} switches={n} video_drain=1 audio_drain=1 held=1 released=1')
    rows.extend(f'KODI_MIXED_NEGATIVE name={n} rejected=1 clear=1' for n in NEG)
    rows.extend(['KODI_MIXED_INVALID null=1 length=1',terminal(True),'coreinit.exit(0)'])
    log='\n'.join(rows);assert verify(log,True)==(165888,92160)
    variants=['\n'.join(rows[:i]+rows[i+1:]) for i in range(len(rows))]
    variants.extend(log.replace(a,b,1) for a,b in [('formats=1','formats=2'),('crc='+CRCS[0],'crc=00000000,00000000,00000000'),('duration=40000','duration=39999'),('first=0','first=1'),('resample=0','resample=1'),('rate=48000','rate=44100'),('released=1','released=0'),('audio_drain=1','audio_drain=0'),('native=1','native=0'),('coreinit.exit(0)','coreinit.exit(1)')])
    for changed in variants:
        try:verify(changed,True)
        except ValueError:continue
        raise AssertionError('false pass')
    assert verify(log.replace(terminal(True),terminal(False)).replace('coreinit.exit(0)',''),False)==(165888,92160)
    print('KODI_MIXED_NATIVE_ORACLE_SELFTEST_PASS')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--selftest',action='store_true');p.add_argument('--log',type=Path);p.add_argument('--native',action='store_true');a=p.parse_args()
    if a.selftest:selftest()
    if a.log:print('KODI_MIXED_NATIVE_ORACLE_PASS',*verify(a.log.read_text(),a.native))
