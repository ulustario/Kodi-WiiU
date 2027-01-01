#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Verify frozen original silent bitstream, decode independently with host FFmpeg."""
import argparse,base64,hashlib,json,re,subprocess,zlib
from pathlib import Path
W,H,COUNT=1280,720,8
SHA="e7a06f3e1c053f4fcb806041ee0567f7767d61856dbedd683398f552511a8311"
DECODE_SHA="e9a11494e11356d5e4c90d6d53eb58e9d1972fc98510aca83b96f5dbff391ee0"
OFFSETS=[0,3977,7148,10541,13845,17015,20209,23529,26880]
CRC=[["b0ddd367","d10147a0","9c19287d"],["45e94dac","395b7c75","0e9bf826"],["94eb04d4","b80e1c47","029ffb47"],["c3b15031","f99e25c1","9526052a"],["9193397b","0bc48f3e","3e7405ea"],["534e25e4","1981fff5","0c172755"],["ca54e683","e545fad0","a9a14ae2"],["9c27f75b","ff08fe3b","1eae8838"]]
def digest(raw):return hashlib.sha256(raw).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("fixture",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
 enc=base64.b64decode(b"".join(a.fixture.read_bytes().split()),validate=True)
 if len(enc)!=26880 or digest(enc)!=SHA:raise ValueError("fixture mismatch")
 spans=[(m.start(),m.end(),enc[m.end()]&31) for m in re.finditer(rb"\x00\x00\x00\x01|\x00\x00\x01",enc) if m.end()<len(enc)]
 if [i for i,j,t in spans if t==9]+[len(enc)]!=OFFSETS:raise ValueError("AUD offsets")
 for n,(lo,hi) in enumerate(zip(OFFSETS,OFFSETS[1:])):
  au=[(i,j,t) for i,j,t in spans if lo<=i<hi]
  if [t for i,j,t in au]!=([9,7,8,6,5] if n==0 else [9,7,8,5]):raise ValueError("NAL profile")
  i,j,t=au[1]
  if enc[j:j+4]!=bytes((0x67,66,0xc0,31)):raise ValueError("SPS profile/level")
  if hi-lo>4096:raise ValueError("AU bound")
 info=json.loads(subprocess.check_output(["ffprobe","-v","error","-f","h264","-show_streams","-of","json","pipe:0"],input=enc))
 stream=info["streams"][0]
 if len(info["streams"])!=1 or stream["codec_name"]!="h264" or stream["width"]!=W or stream["height"]!=H or stream["pix_fmt"]!="yuv420p" or stream["profile"]!="Constrained Baseline" or stream["level"]!=31:raise ValueError("Host stream mismatch")
 # Raw elementary streams have no container PTS; FFprobe's guessed fps can be wrong.
 # Verify the actual SPS VUI timing and progressive/no crop flags.
 traced=subprocess.run(["ffmpeg","-hide_banner","-loglevel","info","-f","h264","-i","pipe:0","-c:v","copy","-bsf:v","trace_headers","-f","null","-"],input=enc,capture_output=True,check=True).stderr.decode()
 for name,value in (("timing_info_present_flag",1),("num_units_in_tick",1),("time_scale",60),("fixed_frame_rate_flag",1),("frame_mbs_only_flag",1),("frame_cropping_flag",0)):
  matches=re.findall(r"\b"+name+r"\s+[01]+\s+=\s+(\d+)",traced)
  if len(matches)<COUNT or any(int(v)!=value for v in matches):raise ValueError("SPS VUI mismatch "+name)
 raw=subprocess.check_output(["ffmpeg","-v","error","-f","h264","-i","pipe:0","-f","rawvideo","-pix_fmt","yuv420p","pipe:1"],input=enc)
 if len(raw)!=COUNT*W*H*3//2 or digest(raw)!=DECODE_SHA:raise ValueError("Host decode mismatch")
 for k in range(COUNT):
  start=k*W*H*3//2
  got=[f"{zlib.crc32(raw[start+o:start+o+s]):08x}" for o,s in ((0,W*H),(W*H,W*H//4),(W*H*5//4,W*H//4))]
  if got!=CRC[k]:raise ValueError("CRC mismatch")
  print("KODI_H264_720_HOST_FRAME index=%d pts=%d crc=%s"%(k,k*3000,"/".join(got)))
 a.out.mkdir(parents=True,exist_ok=True)
 header="#pragma once\n#include <stdint.h>\n#define FIXTURE_WIDTH 1280\n#define FIXTURE_HEIGHT 720\n#define FIXTURE_FRAMES 8\n"
 header+="static const uint8_t fixture_h264[]={\n"
 for i in range(0,len(enc),16):header+=" "+",".join(f"0x{x:02x}" for x in enc[i:i+16])+",\n"
 header+="};\nstatic const unsigned au_offset[]={"+",".join(map(str,OFFSETS))+"};\nstatic const uint32_t fixture_crc[8][3]={\n"
 for r in CRC:header+=" {"+",".join("UINT32_C(0x"+x+")" for x in r)+"},\n"
 header+="};\n"
 (a.out/"fixture_720.h").write_text(header)
 (a.out/"fixture.h264").write_bytes(enc)
 proof=dict(bitstream_sha256=SHA,decode_sha256=DECODE_SHA,header_sha256=digest(header.encode()),bytes=len(enc),offsets=OFFSETS,crc=CRC,width=W,height=H,frames=COUNT,fps=30,profile=66,level=31)
 (a.out/"fixture-proof.json").write_text(json.dumps(proof,indent=2)+"\n")
 print("KODI_H264_720_HOST_PASS frames=8 bytes=26880 profile=66 level=31 width=1280 height=720 fps=30 silent=1")
if __name__=="__main__":main()
