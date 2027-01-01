#!/usr/bin/env python3
"""Stage original Display bytes with one narrow AV-only texture selection method."""
from pathlib import Path
import hashlib,sys
src,out=map(lambda x:Path(x).resolve(),sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
def get(name,sha):
 raw=(src/name).read_bytes();got=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 if got!=sha:raise ValueError('Original Display blob mismatch '+name)
 return raw.decode()
def replace(s,a,b):
 if s.count(a)!=1:raise ValueError('Unique original Display boundary missing '+a)
 return s.replace(a,b)
h=get('display.hpp','c68cb785186b370645a69ace005c88bbfc93fe66')
c=get('display.cpp','2a2b1db765bc07d0fead95158c509996e809516d')
h=replace(h,' bool Present();',' bool Present();\n bool PresentTexture(unsigned sourceTexture);')
c=replace(c,'#include "display.hpp"','#include "av_display.hpp"')
c=replace(c,' bool Draw(){\n  if(!ProcUIInForeground())return false;',' bool Draw(GLuint sourceTexture){\n  if(!ProcUIInForeground()||!sourceTexture||glIsTexture(sourceTexture)!=GL_TRUE)return false;')
c=replace(c,'glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);glUniform1i(samp,0);','glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,sourceTexture);glUniform1i(samp,0);')
c=replace(c,'bool Display::Present(){return m_impl&&m_impl->Draw();}','bool Display::Present(){return m_impl&&m_impl->Draw(m_impl->texture);}\nbool Display::PresentTexture(unsigned sourceTexture){return m_impl&&m_impl->Draw(sourceTexture);}')
(out/'av_display.hpp').write_text(h);(out/'av_display.cpp').write_text(c)
print('KODI_AVDIAG_SINGLE_DISPLAY_STAGE_PASS original_display_only_one_program')
