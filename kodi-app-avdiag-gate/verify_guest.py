#!/usr/bin/env python3
"""Strict actual prebuffered AV submission oracle; not realtime decoding or physical sync."""
import argparse
import re
from pathlib import Path
CRCS=('2f363f3a,3d5fa1e3,22439648','102573f0,d316c2e2,b144c407','fb49a407,62e49376,362b0468','4928363f,8fd948ca,a74cff5f','bfa067d9,174a3cb5,066219e4','84612307,76e5c85b,68aec7e2','8b721252,e7d1e699,dc83a9bf','db0b7f3d,2ab1dd0e,790bfd51')
READY='KODI_WIIU_AX_PCM_READY rate=48000 quantum=144 frames=15360 voices=2 src=none tv=1 drc=1 loop=0 left=2d3ff29b right=782bf9aa'
PASS='KODI_AVDIAG_PASS rc=0 (prebuffered submissions only; no physical AV sync)'

def verify(log):
 pattern=re.compile(r'(KODI_AVDIAG_.*|KODI_WIIU_AX_PCM_READY.*)')
 rows=[m.group(1).strip() for l in log.splitlines() if (m:=pattern.search(l))]
 if not rows or 'CEMU_PPC_TRAP_TAKEN' in log:raise ValueError('missing or failed guest')
 it=iter(rows)
 def read():
  try:return next(it)
  except StopIteration:raise ValueError('missing marker') from None
 def expect(value):
  actual=read()
  if actual!=value:raise ValueError('marker mismatch '+actual)
 def match(expr):
  line=read();m=re.fullmatch(expr,line)
  if not m:raise ValueError('marker mismatch '+line)
  return m
 def menu(s):
  m=match(f'KODI_AVDIAG_MENU session={s} samples=6 max_error=(\\d+) mirror=1')
  if int(m[1])>3:raise ValueError('menu pixel mismatch')
 menu(0);m=match(r'KODI_AVDIAG_START surfaces=1 texture=(\d+) logical=854x480 rate=48000 frames=15360 prebuffered=1');original=int(m[1])
 if not original:raise ValueError('missing original FBO texture')
 textures=[];total=0;upload_bytes=0
 for s,num in ((1,8),(2,2)):
  expect(f'KODI_AVDIAG_TOUCH session={s} play=1 real_route=1')
  for i,crc in enumerate(CRCS):
   match(f'KODI_AVDIAG_STATE session={s} index={i} phase=before program=0 vao=\\d+ fbo=0 gl=0')
   expect(f'KODI_AVDIAG_STATE session={s} index={i} phase=after program=0 vao=0 fbo=0 gl=0')
   expect(f'KODI_AVDIAG_READBACK_RESTORE session={s} index={i} draw=0 read=0 gl=0')
   m=match(f'KODI_AVDIAG_PIXELS session={s} index={i} pixels=409920 max_error=(\\d+) texture=(\\d+)')
   err,tex=map(int,m.groups());total+=409920
   if err>3 or tex!=original:raise ValueError('pixel or render target mismatch')
   expect(f'KODI_AVDIAG_PREBUFFER session={s} index={i} pts={i*40000} crc={crc}')
   expect(f'KODI_AVDIAG_BOUNDARY session={s} index={i} rc=0 gl=0 video_mirror=0')
  expect(f'KODI_AVDIAG_DECODE session={s} ok=1 decoded=8 rendered=8 retained=1 released=1')
  for i in range(8):
   m=match(f'KODI_AVDIAG_UPLOAD session={s} index={i} texture=(\\d+) bytes=1639680 differences=0 gl=0');tex=int(m[1]);upload_bytes+=1639680
   if not tex or tex==original:raise ValueError('invalid uploaded texture')
   if s==1:
    if tex in textures:raise ValueError('alias texture')
    textures.append(tex)
   elif tex!=textures[i]:raise ValueError('unexpected texture identity')
  expect(f'KODI_AVDIAG_UPLOAD_RESTORE session={s} texture={original} ok=1')
  expect(READY);last=0
  for i in range(num):
   for stage in ('BEFORE','AFTER'):
    m=match(f'KODI_AVDIAG_{stage} session={s} index={i} sample=(\\d+) left=(\\d+) right=(\\d+) clock=(\\d+) delay=(\\d+)')
    sample,left,right,clock,delay=map(int,m.groups())
    if not(last<=sample==min(left,right) and max(left,right)<15360 and abs(left-right)<=288 and i*1920<=sample<(i+1)*1920 and clock==sample*1000000//48000 and delay==15360-sample):raise ValueError('AX offset/window mismatch')
    last=sample
   expect(f'KODI_AVDIAG_PRESENT session={s} index={i} texture={textures[i]} pts={i*40000} crc={CRCS[i]} mirror=1')
  if s==1:
   expect('KODI_AVDIAG_DRAIN session=1 consumed=15360 left=15359 right=15359 clock=320000 delay=0')
   expect('KODI_AVDIAG_AUDIO_CLOSE session=1 abort=0 stopped=1 poll_error=0 closed=1')
  else:
   m=match(r'KODI_AVDIAG_TOUCH session=2 back=1 real_route=1 consumed=(\d+)')
   if not max(last,3840)<=int(m[1])<5760:raise ValueError('cancel outside frame2')
   expect('KODI_AVDIAG_AUDIO_CLOSE session=2 abort=1 stopped=1 poll_error=1 closed=1')
  menu(s);expect(f'KODI_AVDIAG_SESSION session={s} stop={int(s==2)} presented={num}')
 expect('KODI_AVDIAG_TEARDOWN clean=1');expect(PASS)
 if list(it) or total!=6558720 or upload_bytes!=26234880 or log.count('coreinit.exit(0)')!=1 or log.index('coreinit.exit(0)')<log.index(PASS):raise ValueError('count or exit mismatch')
 return total

def selftest():
 rows=['KODI_AVDIAG_MENU session=0 samples=6 max_error=0 mirror=1','KODI_AVDIAG_START surfaces=1 texture=19 logical=854x480 rate=48000 frames=15360 prebuffered=1']
 for s,num in ((1,8),(2,2)):
  rows += [f'KODI_AVDIAG_TOUCH session={s} play=1 real_route=1']
  for i,crc in enumerate(CRCS):rows += [f'KODI_AVDIAG_STATE session={s} index={i} phase=before program=0 vao=0 fbo=0 gl=0',f'KODI_AVDIAG_STATE session={s} index={i} phase=after program=0 vao=0 fbo=0 gl=0',f'KODI_AVDIAG_READBACK_RESTORE session={s} index={i} draw=0 read=0 gl=0',f'KODI_AVDIAG_PIXELS session={s} index={i} pixels=409920 max_error=3 texture=19',f'KODI_AVDIAG_PREBUFFER session={s} index={i} pts={i*40000} crc={crc}',f'KODI_AVDIAG_BOUNDARY session={s} index={i} rc=0 gl=0 video_mirror=0']
  rows += [f'KODI_AVDIAG_DECODE session={s} ok=1 decoded=8 rendered=8 retained=1 released=1']
  rows += [f'KODI_AVDIAG_UPLOAD session={s} index={i} texture={20+i} bytes=1639680 differences=0 gl=0' for i in range(8)]
  rows += [f'KODI_AVDIAG_UPLOAD_RESTORE session={s} texture=19 ok=1',READY]
  for i in range(num):
   for stage,off in (('BEFORE',48),('AFTER',576)):
    n=i*1920+off;rows += [f'KODI_AVDIAG_{stage} session={s} index={i} sample={n} left={n} right={n} clock={n*1000000//48000} delay={15360-n}']
   rows += [f'KODI_AVDIAG_PRESENT session={s} index={i} texture={i+20} pts={i*40000} crc={CRCS[i]} mirror=1']
  if s==1:rows += ['KODI_AVDIAG_DRAIN session=1 consumed=15360 left=15359 right=15359 clock=320000 delay=0','KODI_AVDIAG_AUDIO_CLOSE session=1 abort=0 stopped=1 poll_error=0 closed=1']
  else:rows += ['KODI_AVDIAG_TOUCH session=2 back=1 real_route=1 consumed=3840','KODI_AVDIAG_AUDIO_CLOSE session=2 abort=1 stopped=1 poll_error=1 closed=1']
  rows += [f'KODI_AVDIAG_MENU session={s} samples=6 max_error=0 mirror=1',f'KODI_AVDIAG_SESSION session={s} stop={int(s==2)} presented={num}']
 rows += ['KODI_AVDIAG_TEARDOWN clean=1',PASS,'coreinit.exit(0)']
 log='\n'.join(rows);assert verify(log)==6558720
 for old,new in (('max_error=3','max_error=4'),('video_mirror=0','video_mirror=1'),('rc=0 gl=0 video_mirror=0','rc=1 gl=0 video_mirror=0'),('draw=0 read=0','draw=1 read=0'),('phase=before program=0 vao=0 fbo=0','phase=before program=0 vao=0 fbo=1'),('differences=0','differences=1'),('phase=after program=0','phase=after program=1'),('texture=19 ok=1','texture=19 ok=0'),('texture=21','texture=20'),('crc='+CRCS[0],'crc=00000000,00000000,00000000'),('sample=48 left=48 right=48 clock=1000 delay=15312','sample=1920 left=1920 right=1920 clock=40000 delay=13440'),('clock=1000','clock=1001'),('src=none','src=linear'),('consumed=3840','consumed=5760'),('poll_error=1','poll_error=0'),('released=1','released=0'),('coreinit.exit(0)','coreinit.exit(1)')):
  try:verify(log.replace(old,new,1))
  except ValueError:continue
  raise AssertionError('false pass '+new)
 print('KODI_AVDIAG_ORACLE_SELFTEST_PASS')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--selftest',action='store_true');p.add_argument('--log',type=Path);a=p.parse_args()
 if a.selftest:selftest()
 if a.log:print('KODI_AVDIAG_ORACLE_PASS pixels='+str(verify(a.log.read_text())))
