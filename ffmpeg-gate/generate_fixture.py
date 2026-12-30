#!/usr/bin/env python3
"""Genera fixture H264 sintetica e oracolo indipendente tramite FFmpeg host.
Nessun file in ingresso, nessun accesso alla rete, nessun audio.
"""
import hashlib
import subprocess
import zlib

W, H, N = 96, 48, 8


def generate():
    raw = bytearray()
    for n in range(N):
        raw.extend((32+(x//16)*24+(y//12)*5+(n*11 if (x+y+n)%17<6 else 0))%220+16
                   for y in range(H) for x in range(W))
        raw.extend(64+((x//8+y//6+n)%8)*16
                   for y in range(H//2) for x in range(W//2))
        raw.extend(192-((x//8+2*(y//6)+n)%8)*16
                   for y in range(H//2) for x in range(W//2))
    enc = ['ffmpeg','-hide_banner','-loglevel','error','-f','rawvideo',
           '-pix_fmt','yuv420p','-s',f'{W}x{H}','-r','25','-i','pipe:0',
           '-an','-c:v','libx264','-profile:v','baseline','-preset','veryslow',
           '-tune','zerolatency','-x264-params',
           'keyint=1:min-keyint=1:scenecut=0:bframes=0:threads=1:repeat-headers=1:aud=1',
           '-crf','18','-bsf:v','filter_units=remove_types=6','-f','h264','pipe:1']
    stream = subprocess.run(enc,input=raw,capture_output=True,check=True).stdout
    decoded = subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-threads','1',
                              '-i','pipe:0','-an','-f','rawvideo','-pix_fmt','yuv420p','pipe:1'],
                             input=stream,capture_output=True,check=True).stdout
    assert len(decoded)==N*W*H*3//2
    sz=W*H
    crc=[]
    for n in range(N):
        planes=decoded[n*sz*3//2:(n+1)*sz*3//2]
        crc.append([zlib.crc32(planes[:sz]),zlib.crc32(planes[sz:sz+sz//4]),
                    zlib.crc32(planes[sz+sz//4:])])
    version=subprocess.check_output(['ffmpeg','-version']).decode().splitlines()[0]
    print('/* Generato da generate_fixture.py: solo grafica sintetica, nessun audio.')
    print(' * Generatore/oracolo: '+version)
    print(' * SHA256 Annex B: '+hashlib.sha256(stream).hexdigest())
    print(' */\n#ifndef KODI_WIIU_FFMPEG_FIXTURE_H\n#define KODI_WIIU_FFMPEG_FIXTURE_H\n#include <stdint.h>')
    print(f'enum {{ FIXTURE_WIDTH={W}, FIXTURE_HEIGHT={H}, FIXTURE_FRAMES={N} }};')
    print('static const uint8_t fixture_h264[] = {')
    for i in range(0,len(stream),16):
        print('    '+', '.join(f'0x{x:02x}' for x in stream[i:i+16])+',')
    print('};\nstatic const uint32_t fixture_crc[FIXTURE_FRAMES][3] = {')
    for c in crc:
        print('    { '+', '.join(f'UINT32_C(0x{x:08x})' for x in c)+' },')
    print('};\n#endif')


if __name__ == '__main__':
    generate()
