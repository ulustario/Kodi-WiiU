#!/usr/bin/env python3
"""Materialize only previously generated original synthetic mixed AV containers."""
import base64,hashlib,importlib.util,json,lzma,re,struct,sys
from pathlib import Path
def sha(x):return hashlib.sha256(x).hexdigest()
def blob(x):return hashlib.sha1(b'blob '+str(len(x)).encode()+b'\0'+x).hexdigest()
def fnv(b):
    h=2166136261
    for x in b:h=((h^x)*16777619)&0xffffffff
    return h
def generate(repo,out):
    repo,out=Path(repo),Path(out);out.mkdir(parents=True,exist_ok=True)
    root=Path(__file__).parent
    audio=repo/'kodi-ffaudio-gate/generate_native_fixture.py';video=repo/'ffmpeg-gate/source/fixture_h264.h'
    if blob(audio.read_bytes())!='7f7b31beef8f56899a848cc8d5af29f3cd501669' or blob(video.read_bytes())!='c9a25143b1955c481b070100f4cc01d519f94a41':raise ValueError('Original fixture source pin')
    # The archive contains only remux output of the host generator; no decoder/oracle output.
    m=json.loads((root/'fixtures.json').read_text())
    packed=base64.b64decode(b''.join((root/'fixtures.xz.b64').read_bytes().split()),validate=True)
    if sha(packed)!=m['archive_sha256']:raise ValueError('Mixed fixture archive hash')
    raw=lzma.decompress(packed);assert sha(raw)==m['raw_sha256'] and len(raw)==322817
    names=['mixed-aac.mp4','mixed-pcm-le.mov','mixed-pcm-be.mov','wrong-rate.mov','wrong-channels.mov','offset.mov','silent.mp4','audio-only.m4a','three-streams.mov','short-audio.mov','truncated.mp4']
    assert [r['name'] for r in m['entries']]==names
    header=['#pragma once','#include <cstdint>','namespace kodi_mixed_fixture {']
    pos=0
    for row in m['entries']:
        name=row['name'];n=row['size'];data=raw[pos:pos+n];pos+=n
        assert n>0 and len(data)==n and sha(data)==row['sha256']
        symbol=re.sub(r'[^a-zA-Z0-9]','_',name)
        header.append('inline constexpr std::uint8_t '+symbol+'[]={')
        for i in range(0,n,16):header.append(' '+','.join(f'0x{x:02x}' for x in data[i:i+16])+',')
        header.append('};')
        header.append(f'inline constexpr std::uint32_t {symbol}_fnv=0x{fnv(data):08x};')
        print('KODI_MIXED_FIXTURE',name,n,row['sha256'])
    assert pos==len(raw)
    spec=importlib.util.spec_from_file_location('original_audio_fixture',audio)
    original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
    entries=list(struct.iter_unpack('<Hh',base64.b64decode(original.ENCODED['aac_expected_sparse'],validate=True)))
    assert len(entries)==603 and sorted(set(i for i,v in entries))==[i for i,v in entries]
    ref=[0]*(15360*2)
    for i,v in entries:assert 0<=i<len(ref) and v;ref[i]=v
    assert sha(struct.pack('<'+'h'*len(ref),*ref))=='7fef9b4d8f73da2d477ee260f4d51a96788aa64b7d44db067f96cd18eca0bd02'
    header.extend(['struct Expected {std::uint16_t index;std::int16_t value;};','inline constexpr Expected aac_expected[]={'])
    header.extend(f' {{{i},{v}}},' for i,v in entries);header.extend(['};','}'])
    (out/'fixture_mixed.hpp').write_text('\n'.join(header)+'\n')
    print('KODI_MIXED_FIXTURE_STAGE_PASS',m['archive_sha256'],sha((out/'fixture_mixed.hpp').read_bytes()))
if __name__=='__main__':generate(*sys.argv[1:])
