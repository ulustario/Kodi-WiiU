#!/usr/bin/env python3
"""Strict ordered host/native guest oracle for actual FFmpeg 6 AAC/PCM decode."""
import argparse,re
from pathlib import Path
PREFIX="KODI_FFAUDIO_"
START=PREFIX+"START avcodec=60.3.100 avformat=60.3.100 resample=0"
DECODE=re.compile(PREFIX+r"DECODE codec=(aac|pcm_le|pcm_be) rate=48000 channels=2 frames=15360 packets=(\d+) blocks=15 first=0 end=15360 owned=1 errors=0 max_error=(\d+) different=(\d+) peak=(\d+),(\d+) pos=4800,12000 nonzero=(\d+),(\d+)")
NEG=PREFIX+"NEGATIVE rate=1 channels=1 pts=1 trunc=1 null=1 length=1"
EXIT="The title terminated the process by calling coreinit.exit(0)"
def terminal(native):return PREFIX+f"PASS rc=0 native={int(native)} (no physical audio or AV sync proof)"
def verify(log,native=False):
 rows=log.splitlines()
 if native:markers=[r.split("[OSConsole] ",1)[1].strip() for r in rows if "[OSConsole] "+PREFIX in r]
 else:markers=[r.strip() for r in rows if r.startswith(PREFIX)]
 if len(markers)!=6 or markers[0]!=START or markers[-2:]!=[NEG,terminal(native)]:raise ValueError("invalid ordered FF audio markers")
 results=[]
 for codec,row in zip(("aac","pcm_le","pcm_be"),markers[1:4]):
  m=DECODE.fullmatch(row)
  if not m or m[1]!=codec:raise ValueError("wrong codec/sample metadata")
  packets,error,diff,p0,p1,n0,n1=map(int,m.groups()[1:])
  if codec=="aac":
   if packets!=16 or error>1 or diff>30720 or (error==0)!=(diff==0) or not 917<=p0<=919 or not 1751<=p1<=1753 or not 0<n0<=15360 or not 0<n1<=15360:raise ValueError("AAC sample oracle failed")
   if not native and (error,diff,p0,p1,n0,n1)!=(0,0,918,1752,242,361):raise ValueError("same-source scalar host AAC differs")
  elif (packets,error,diff,p0,p1,n0,n1)!=(15,0,0,1234,2345,1,1):raise ValueError("PCM not lossless")
  results.append((codec,packets,error,diff,p0,p1))
 if native:
  exits=[i for i,r in enumerate(rows) if "The title terminated the process by calling coreinit.exit(" in r]
  passed=[i for i,r in enumerate(rows) if "[OSConsole] "+terminal(True) in r]
  if len(exits)!=1 or len(passed)!=1 or passed[0]>=exits[0] or EXIT not in rows[exits[0]]:raise ValueError("no actual guest0")
  if any(re.search(r"CEMU_PPC_TRAP_TAKEN|unimplemented HLE|unsupported HLE|DSI exception",r,re.I) for r in rows):raise ValueError("trap/unsupported HLE")
 return results
def selftest():
 a=PREFIX+"DECODE codec=aac rate=48000 channels=2 frames=15360 packets=16 blocks=15 first=0 end=15360 owned=1 errors=0 max_error=0 different=0 peak=918,1752 pos=4800,12000 nonzero=242,361"
 p=PREFIX+"DECODE codec=pcm_le rate=48000 channels=2 frames=15360 packets=15 blocks=15 first=0 end=15360 owned=1 errors=0 max_error=0 different=0 peak=1234,2345 pos=4800,12000 nonzero=1,1"
 rows=[START,a,p,p.replace("pcm_le","pcm_be"),NEG]
 host="\n".join(rows+[terminal(False)])
 guest="\n".join("[OSConsole] "+r for r in rows+[terminal(True)])+"\n"+EXIT
 assert len(verify(host))==len(verify(guest,True))==3
 for bad in (host.replace("rate=48000","rate=44100"),host.replace("channels=2","channels=1"),host.replace("owned=1","owned=0"),host.replace("end=15360","end=15359"),host.replace("errors=0","errors=1"),host.replace("pos=4800,12000","pos=0,12000"),host.replace("trunc=1","trunc=0"),host.replace("resample=0","resample=1"),host.replace("max_error=0","max_error=2"),host.replace("packets=16","packets=15"),host.replace("native=0","native=1"),host+"\n"+START):
  try:verify(bad)
  except ValueError:continue
  raise AssertionError("incorrect host oracle accepted")
 for bad in (guest.replace(EXIT,""),guest.replace(EXIT,EXIT.replace("(0)","(1)")),guest+"\nCEMU_PPC_TRAP_TAKEN",guest.replace("[OSConsole] ",""),guest.replace("max_error=0","max_error=2")):
  try:verify(bad,True)
  except ValueError:continue
  raise AssertionError("incorrect guest oracle accepted")
 # At most 1 LSB target AAC, without loosening PCM checks.
 target=guest.replace("max_error=0 different=0 peak=918","max_error=1 different=2 peak=917",1)
 assert verify(target,True)[0][2:4]==(1,2)
 print("KODI_FFAUDIO_ORACLE_SELFTEST_PASS")
if __name__=="__main__":
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--selftest",action="store_true");p.add_argument("--log",type=Path);p.add_argument("--native",action="store_true");a=p.parse_args()
 if a.selftest:selftest()
 else:
  if not a.log:p.error("actual host or guest log required")
  print("KODI_FFAUDIO_ORACLE_PASS",verify(a.log.read_text(errors="replace"),a.native))
