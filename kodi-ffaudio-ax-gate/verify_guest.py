#!/usr/bin/env python3
"""Strict FFmpeg-to-AX finite diagnostic; no physical audio or AV sync proof."""
import argparse
import re
from pathlib import Path

SESSIONS = [('pcm_le', True), ('aac', False), ('pcm_le', False), ('pcm_be', False)]
HASHES = {'aac': ('80df7c41', '4d96c692'), 'pcm_le': ('2d3ff29b', '782bf9aa'), 'pcm_be': ('2d3ff29b', '782bf9aa')}

def verify(log):
    p = re.compile(r'(KODI_FFAX_.*|KODI_WIIU_AX_PCM_READY.*)')
    rows = [m.group(1).strip() for line in log.splitlines() if (m := p.search(line))]
    if len(rows) != 21:
        raise ValueError('unexpected marker count')
    for i, (codec, abort) in enumerate(SESSIONS):
        d, ready, progress, end, close = rows[i*5:i*5+5]
        left, right = HASHES[codec]
        if d != f'KODI_FFAX_DECODE codec={codec} rate=48000 frames=15360 errors=0 left={left} right={right}':
            raise ValueError('decoded samples')
        m = re.fullmatch(r'KODI_WIIU_AX_PCM_READY rate=48000 quantum=(\d+) frames=15360 voices=2 src=none tv=1 drc=1 loop=0 left='+left+' right='+right, ready)
        if not m or not 1 <= int(m[1]) <= 1024:
            raise ValueError('AX native sample ownership')
        quantum = int(m[1])
        m = re.fullmatch(r'KODI_FFAX_PROGRESS codec='+codec+r' consumed=(\d+) left=(\d+) right=(\d+) clock=(\d+) delay=(\d+) callbacks=(\d+)', progress)
        if not m:
            raise ValueError('progress marker')
        consumed, l, r, clock, delay, callbacks = map(int,m.groups())
        if not (0 < consumed == min(l,r) < 15360 and max(l,r)<15360 and abs(l-r)<=2*quantum and clock==consumed*1000000//48000 and delay==15360-consumed and callbacks>0):
            raise ValueError('actual clock progression')
        if abort:
            if end != f'KODI_FFAX_ABORT codec={codec} stopped=1 poll_error=1':
                raise ValueError('abort')
        else:
            m = re.fullmatch(r'KODI_FFAX_DRAIN codec='+codec+r' consumed=15360 left=15359 right=15359 clock=320000 delay=0 updates=(\d+)',end)
            if not m or int(m[1])<=3:
                raise ValueError('natural drain')
        if close != f'KODI_FFAX_CLOSE codec={codec} closed=1 interrupt={int(abort)}':
            raise ValueError('cleanup')
    if rows[-1] != 'KODI_FFAX_PASS rc=0 native=1 (not physical audio or AV sync proof)' or log.count('coreinit.exit(0)')!=1:
        raise ValueError('termination')
    if log.index('coreinit.exit(0)')<log.index(rows[-1]):
        raise ValueError('termination order')


def selftest():
    rows=[]
    for codec,abort in SESSIONS:
        left,right=HASHES[codec]
        rows += [f'KODI_FFAX_DECODE codec={codec} rate=48000 frames=15360 errors=0 left={left} right={right}',f'KODI_WIIU_AX_PCM_READY rate=48000 quantum=144 frames=15360 voices=2 src=none tv=1 drc=1 loop=0 left={left} right={right}',f'KODI_FFAX_PROGRESS codec={codec} consumed=144 left=144 right=144 clock=3000 delay=15216 callbacks=2',
                 f'KODI_FFAX_ABORT codec={codec} stopped=1 poll_error=1' if abort else f'KODI_FFAX_DRAIN codec={codec} consumed=15360 left=15359 right=15359 clock=320000 delay=0 updates=100',f'KODI_FFAX_CLOSE codec={codec} closed=1 interrupt={int(abort)}']
    rows += ['KODI_FFAX_PASS rc=0 native=1 (not physical audio or AV sync proof)','coreinit.exit(0)']
    log='\n'.join(rows);verify(log)
    for old,new in [('left=80df7c41','left=80df7c42'),('src=none','src=linear'),('clock=3000','clock=3001'),('poll_error=1','poll_error=0'),('left=15359','left=15358'),('closed=1','closed=0'),('coreinit.exit(0)','coreinit.exit(1)')]:
        try:verify(log.replace(old,new,1))
        except ValueError:continue
        raise AssertionError('false pass: '+new)
    print('KODI_FFAX_ORACLE_SELFTEST_PASS')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--selftest',action='store_true');ap.add_argument('--log',type=Path);a=ap.parse_args()
    if a.selftest:selftest()
    if a.log:verify(a.log.read_text());print('KODI_FFAX_ORACLE_PASS')
