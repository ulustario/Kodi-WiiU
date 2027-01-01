#!/usr/bin/env python3
"""Stage bounded genuine original Kodi packet and picture bridge from exact sources."""
from pathlib import Path
import hashlib,sys,subprocess
PIN='a3a448d26b8d560a65655dab2cd122994dc4e146'
ORIGINAL={
 'xbmc/cores/VideoPlayer/DVDDemuxers/DVDDemuxUtils.cpp':'66127c200f0e2275863d5c2daec0bc21dca4e1c0',
 'xbmc/cores/VideoPlayer/DVDDemuxers/DVDDemuxUtils.h':'dcb44bc32463d42bcfde9f4c32db061873197c1d',
 'xbmc/cores/VideoPlayer/Interface/DemuxPacket.h':'a8ffb9807b3e5a67831dba3c87209b4e9657df57',
 'xbmc/cores/VideoPlayer/Interface/DemuxCrypto.h':'b5a7dffee48a734243399e73288182a3a9765727',
 'xbmc/cores/VideoPlayer/DVDDemuxers/DVDDemuxFFmpeg.cpp':'1aebc3dcbc6c08b0776109b123d9c537f4f70299',
 'xbmc/cores/VideoPlayer/DVDCodecs/Audio/DVDAudioCodecFFmpeg.cpp':'cbc806030dc191a715a07fb6764e2aa66b287687',
 'xbmc/platform/linux/MemUtils.cpp':'09dd22fa62ee2708475c85f00551bea40e2b7377',
 'xbmc/utils/MemUtils.h':'026690864fe3777880ae9aa0d7302178b143cb8a',
 'xbmc/addons/kodi-dev-kit/include/kodi/c-api/addon-instance/inputstream/demux_packet.h':'79686abc9b7b2380c1950eceefc50673faee4fc1',
 'xbmc/addons/kodi-dev-kit/include/kodi/c-api/addon-instance/inputstream/stream_crypto.h':'d15b48ec6ad51335b27291d8623ad1b7eb3ad4af',
 'xbmc/cores/VideoPlayer/VideoRenderers/VideoShaders/ConversionMatrix.cpp':'c7ed7471b098f4f57fc891dfba6cf149d4c0b1bc',
 'xbmc/cores/VideoPlayer/VideoRenderers/VideoShaders/ConversionMatrix.h':'4f43fc0475eeaa9cba45e5322b1be5d8c0566238',
}
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def get(path,pin):
    raw=Path(path).read_bytes()
    if blob(raw)!=pin:raise ValueError('Original blob mismatch '+str(path))
    return raw
def change(s,a,b):
    if s.count(a)!=1:raise ValueError('Boundary mismatch '+a)
    return s.replace(a,b)
def main(kodi,mixed,local,out):
    kodi,mixed,local,out=map(Path,(kodi,mixed,local,out))
    if subprocess.check_output(['git','-C',str(kodi),'rev-parse','HEAD'],text=True).strip()!=PIN:raise ValueError('Kodi pin')
    data={n:get(kodi/n,h) for n,h in ORIGINAL.items()}
    out.mkdir(parents=True,exist_ok=True)
    s=get(mixed/'source/mixed_decode.cpp','14307b1c8fde563a9b7c1427a972372625848dd8').decode()
    s=change(s,'#include "mixed_decode.hpp"','#include "mixed_decode.hpp"\n#include "original_bridge.hpp"')
    s=change(s,'bool receive(Resources& r,AVCodecContext* context,AVRational tb,Result& out,bool draining,bool video){','bool receive(Resources& r,AVCodecContext* context,AVRational tb,Result& out,bool draining,bool video,OriginalBridge& bridge,const AVCodecParameters* vp){')
    s=change(s,'const bool ok=video?video_append(r,out):append(*r.work,tb,out.audio);','const bool ok=video?(video_append(r,out)&&bridge.picture(context,vp,r.work,unsigned(out.video.size()-1))):append(*r.work,tb,out.audio);')
    s=change(s,'bool decode_impl(Input& in,Result& out){','bool decode_impl(Input& in,Result& out,OriginalBridge& bridge){')
    s=change(s,'bool video=stream==vi;auto* context=video?r.video:r.audio;','bool video=stream==vi;auto* context=video?r.video:r.audio;\n    if(!bridge.packet(*r.packet,video?vs->time_base:audio_tb,video))return false;')
    s=change(s,'receive(r,context,video?us:audio_tb,out,false,video)','receive(r,context,video?us:audio_tb,out,false,video,bridge,vp)')
    s=change(s,'receive(r,r.video,us,out,true,true)','receive(r,r.video,us,out,true,true,bridge,vp)')
    s=change(s,'receive(r,r.audio,audio_tb,out,true,false)','receive(r,r.audio,audio_tb,out,true,false,bridge,vp)')
    s=change(s,'return out.held_after_close&&out.released;','return out.held_after_close&&out.released&&bridge.complete();')
    s=change(s,'bool decode(const std::uint8_t* bytes,std::size_t size,Result& out){','bool decode_with_original_bridge(const std::uint8_t* bytes,std::size_t size,Result& out,OriginalBridge& bridge){')
    s=change(s,'decode_impl(in,candidate)','decode_impl(in,candidate,bridge)')
    (out/'mixed_original.cpp').write_text(s)
    src=get(local/'source/local_playback.cpp','90eb13407502c917c193f972dfd1c0b24b271f0e').decode()
    get(local/'source/local_playback.h','4a7a88822dc80fa529f2cfb696c7d7caff2698fa')
    h=src[src.index('void init_picture'):src.index('struct State {')]
    (out/'picture_helpers.inc').write_text(h)
    # Solo gli allocator originali usati da DemuxUtils; niente /proc su Wii U.
    raw=data['xbmc/platform/linux/MemUtils.cpp'];a=raw.index(b'void* AlignedMalloc');b=raw.index(b'void GetMemoryStatus')
    (out/'demux_mem.cpp').write_bytes(raw.split(b'#include',1)[0]+b'#include "utils/MemUtils.h"\n#include <cstdlib>\n#include <stdexcept>\nnamespace KODI { namespace MEMORY {\n'+raw[a:b]+b'} }\n')
    (out/'utils').mkdir(exist_ok=True)
    (out/'utils/log.h').write_text('#pragma once\n#include "kodi_clog_original.h"\n')
    proof=[f'{h} {p}' for p,h in ORIGINAL.items()]
    for name in ('mixed_original.cpp','picture_helpers.inc','demux_mem.cpp','utils/log.h'):
        proof.append(f'{hashlib.sha256((out/name).read_bytes()).hexdigest()} {name}')
    (out/'mixed-original-source-proof.txt').write_text('\n'.join(proof)+'\n')
    print('KODI_MIXED_ORIGINAL_SOURCE_STAGE_PASS')
if __name__=='__main__':main(*sys.argv[1:])
