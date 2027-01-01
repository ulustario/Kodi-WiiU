#!/usr/bin/env python3
"""Remux original synthetic H264 and previously qualified nonmusical impulse fixtures."""
import argparse,base64,hashlib,importlib.util,re,struct,subprocess
from pathlib import Path
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def generate(repo,out):
    repo,out=Path(repo),Path(out);out.mkdir(parents=True,exist_ok=True)
    source=repo/'ffmpeg-gate/source/fixture_h264.h';raw=source.read_bytes()
    if blob(raw)!='c9a25143b1955c481b070100f4cc01d519f94a41':raise ValueError('H264 original fixture pin')
    annex=bytes(int(x,16) for x in re.findall(r'0x[0-9a-f]{2}',raw.decode().split('fixture_h264[] = {',1)[1].split('};',1)[0]))
    assert sha(annex)=='abe20dafd6694a54aa022a5098243f7c166adefaa683cc41e157fb7c0257fae9'
    (out/'source.h264').write_bytes(annex)
    audio=repo/'kodi-ffaudio-gate/generate_native_fixture.py'
    if blob(audio.read_bytes())!='7f7b31beef8f56899a848cc8d5af29f3cd501669':raise ValueError('Audio original fixture pin')
    spec=importlib.util.spec_from_file_location('original_audio_fixture',audio)
    original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
    data={k:base64.b64decode(v,validate=True) for k,v in original.ENCODED.items()}
    files={'aac.m4a':data['aac'],'pcm.mov':data['pcm_le_prefix']+original.pcm_raw(False),
           'pcm-be.mov':data['pcm_be_prefix']+original.pcm_raw(True),'wrong-rate.m4a':data['wrong_rate'],
           'wrong-channels.m4a':data['wrong_channels'],
           'nonzero-pts.mov':data['nonzero_pts_prefix']+original.pcm_raw(False)+data['nonzero_pts_suffix']}
    assert {k:sha(v) for k,v in files.items()}==original.EXPECTED_SHA
    for name,value in files.items():(out/name).write_bytes(value)
    pcm=original.pcm_raw(False);assert len(pcm)==15360*4
    (out/'input.pcm').write_bytes(pcm);(out/'short.pcm').write_bytes(pcm[:30720])
    ref=[0]*(15360*2);entries=list(struct.iter_unpack('<Hh',data['aac_expected_sparse']))
    assert len(entries)==603 and sorted(set(i for i,v in entries))==[i for i,v in entries]
    for i,v in entries:assert 0<=i<len(ref) and v;ref[i]=v
    raw=struct.pack('<'+'h'*len(ref),*ref)
    assert sha(raw)=='7fef9b4d8f73da2d477ee260f4d51a96788aa64b7d44db067f96cd18eca0bd02'
    (out/'aac-ref.pcm').write_bytes(raw)
    (out/'audio-only.m4a').write_bytes(files['aac.m4a'])
    base=['ffmpeg','-v','error','-y']
    video=['-fflags','+genpts','-r','25','-f','h264','-i','source.h264']
    def mixed(name,audio,extra=(),opts=()):
        # Stream copy: nessuna nuova codifica audio o video, nessun asset esterno.
        subprocess.run(base+list(extra)+video+['-i',audio,'-map','0:v:0','-map','1:a:0','-c','copy','-video_track_timescale','90000']+list(opts)+[name],cwd=out,check=True)
    for name,src in (('mixed-aac.mp4','aac.m4a'),('mixed-pcm-le.mov','pcm.mov'),('mixed-pcm-be.mov','pcm-be.mov')):
        mixed(name,src,opts=('-movflags','+faststart'))
    mixed('wrong-rate.mov','wrong-rate.m4a');mixed('wrong-channels.mov','wrong-channels.m4a')
    # Senza copyts il remux normalizza l'offset: verifica che il negativo conservi 40 ms.
    mixed('offset.mov','nonzero-pts.mov',extra=('-copyts',))
    subprocess.run(base+video+['-c','copy','-video_track_timescale','90000','silent.mp4'],cwd=out,check=True)
    subprocess.run(base+video+['-i','aac.m4a','-i','aac.m4a','-map','0:v:0','-map','1:a:0','-map','2:a:0','-c','copy','-video_track_timescale','90000','three-streams.mov'],cwd=out,check=True)
    subprocess.run(base+video+['-f','s16le','-ar','48000','-ac','2','-i','short.pcm','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','pcm_s16le','-video_track_timescale','90000','short-audio.mov'],cwd=out,check=True)
    (out/'truncated.mp4').write_bytes((out/'mixed-aac.mp4').read_bytes()[:3000])
    for path in sorted(out.iterdir()):
        if path.is_file():print(path.name,len(path.read_bytes()),sha(path.read_bytes()))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('repo',type=Path);p.add_argument('out',type=Path);a=p.parse_args();generate(a.repo,a.out)
