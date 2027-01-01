#!/usr/bin/env python3
"""Stage isolated offscreen GX2GL frame-boundary experiment from exact failed AV baseline."""
import hashlib
from pathlib import Path
import sys

PINS={
    'CMakeLists.txt':'4e6c60eb9f9975034fd7e4e801b8115f86ad2a61',
    'build.sh':'4989e826a207b92c34db0ae047cfafffb1b0a7e6',
    'stage_display.py':'2f7affff0b03c4e70a281ac4b59f6f4336d39934',
    'source/main.cpp':'68d4051fc3ea10c57599c86d300c73ec0df39283',
}
def blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
def change(s,a,b):
    if s.count(a)!=1:
        raise ValueError('Boundary mismatch '+a)
    return s.replace(a,b)
def cut(s,a,b,replacement):
    if s.count(a)!=1 or s.count(b)!=1:
        raise ValueError('Boundary mismatch '+a)
    begin=s.index(a);end=s.index(b,begin)
    return s[:begin]+replacement+s[end:]
def stage(base,out):
    base,out=Path(base),Path(out)
    if out.exists():
        raise ValueError('Refusing to overwrite staged source')
    src={}
    for name,pin in PINS.items():
        data=(base/name).read_bytes()
        if blob(data)!=pin:
            raise ValueError('Original AV source changed '+name)
        src[name]=data.decode()
    m=src['source/main.cpp']
    # Mantiene renderer, oracolo pixel e ripristino GL originali.
    # Esegue solo la prima sessione del decoder; niente AX o upload texture.
    m=cut(m,' bool Upload(){','public:\n','')
    m=change(m,'  bool ok=CloseAudio(true);\n  if(std::any_of(textures.begin(),textures.end(),[](GLuint t){return t!=0;})){glDeleteTextures(VideoFrames,textures.data());for(auto& t:textures){if(t&&glIsTexture(t)!=GL_FALSE)ok=false;t=0;}if(glGetError()!=GL_NO_ERROR)ok=false;}','  bool ok=true;')
    m=change(m,'  session=1;if(!TapPlay(epoch+1000000000LL)||!Play(false))return false;\n  session=2;if(!TapPlay(epoch+3000000000LL)||!Play(true))return false;\n  return true;','''  session=1;if(!TapPlay(epoch+1000000000LL))return false;
  const auto r=PlayFixture(Receive,this);
  const bool pass=r.status==PlaybackStatus::Complete&&rendered==VideoFrames&&r.presented==VideoFrames&&r.decoded==VideoFrames&&r.reused==6&&r.ffmpeg_rc==0&&r.held_after_decoder_close&&r.pool_released;
  OSReport("KODI_AVDIAG_DECODE session=1 ok=%u decoded=%u rendered=%u retained=%u released=%u\\n",unsigned(pass),r.decoded,rendered,unsigned(r.held_after_decoder_close),unsigned(r.pool_released));
  return pass;''')
    m=change(m,'  return PresentDecision::Continue;','''  // Solo confine frame nativo. Il video resta nel FBO offscreen.
  // Nessun disegno/mirror Display dopo Menu() iniziale.
  const int boundary=GX2GL_Present();
  const GLenum boundaryGl=glGetError();
  OSReport("KODI_AVDIAG_BOUNDARY index=%u rc=%d gl=%x video_mirror=0\\n",i,boundary,unsigned(boundaryGl));
  return boundary==0&&boundaryGl==GL_NO_ERROR?PresentDecision::Continue:PresentDecision::Failed;''')
    m=change(m,' bool settingsLive{},menuLive{},screenLive{},videoLive{},audioLive{};',' bool settingsLive{},menuLive{},screenLive{},videoLive{};')
    m=change(m,' std::array<GLuint,VideoFrames> textures{};\n','')
    m=change(m,'  OSReport("KODI_AVDIAG_START surfaces=1 texture=%u logical=854x480 rate=48000 frames=15360 prebuffered=1\\n",originalTexture);return true;','  OSReport("KODI_AVDIAG_START surfaces=1 texture=%u logical=854x480 offscreen=1 audio=0\\n",originalTexture);return true;')
    m=m.replace('KODI_AVDIAG_','KODI_AVBOUNDARY_').replace('(prebuffered submissions only; no physical AV sync)','(offscreen frame boundary only; no audio or timing claim)')
    c=src['CMakeLists.txt'].replace('avdiag','frameboundary')
    c=change(c,' "${REPO}/kodi-ax-pcm-gate/source/ax_pcm.cpp"','')
    c=c.replace('Kodi Wii U AV Diagnostic','Kodi Wii U Offscreen Boundary Diagnostic').replace('SHORTNAME "Kodi AV"','SHORTNAME "Kodi Boundary"')
    b=src['build.sh'].replace('avdiag','frameboundary')
    b=change(b,"'VPADRead' 'OSInitMutex' 'AXAcquireVoice' 'AXGetVoiceOffsets' 'AXQuit' 'kodiwiiu::audio_start(' 'kodiwiiu::audio_poll()' 'kodi_local_app::Display::PresentTexture('","'VPADRead' 'OSInitMutex'")
    b=change(b,"if grep -F 'CreateUUID' \"$out/$mode-symbols.txt\";then exit 1;fi","if grep -E 'CreateUUID|kodiwiiu::audio_start|kodiwiiu::audio_poll|AXAcquireVoice' \"$out/$mode-symbols.txt\";then exit 1;fi")
    b=b.replace('KODI_AVDIAG_BUILD_PASS','KODI_AVBOUNDARY_BUILD_PASS')
    # La prova sorgente registra ancora lo staging Display originale e il sorgente generato.
    files={'source/main.cpp':m,'CMakeLists.txt':c,'build.sh':b,'stage_display.py':src['stage_display.py'],'verify_guest.py':(Path(__file__).parent/'verify_guest.py').read_text()}
    for name,data in files.items():
        path=out/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(data)
    print('KODI_AVBOUNDARY_STAGE_PASS original AV baseline pinned; no audio, no video mirror')
if __name__=='__main__':
    stage(*sys.argv[1:])
