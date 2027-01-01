#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Staging esatto del corpo originale LoadPlane e shader progressivo Kodi 21.3."""
import argparse, hashlib, pathlib, subprocess
PIN='a3a448d26b8d560a65655dab2cd122994dc4e146'
def main():
 p=argparse.ArgumentParser();p.add_argument('checkout',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args()
 def git(*args):return subprocess.check_output(['git','-c','safe.directory='+str(a.checkout.resolve()),'-C',str(a.checkout),*args])
 if git('rev-parse','HEAD').decode().strip()!=PIN:raise RuntimeError('Pin Kodi errato')
 a.out.mkdir(parents=True,exist_ok=True);manifest=[]
 def source(path):
  raw=git('show',PIN+':'+path)
  if (a.checkout/path).read_bytes()!=raw:raise RuntimeError('Checkout modificato '+path)
  manifest.append(hashlib.sha256(raw).hexdigest()+'  '+path);return raw.decode('utf-8')
 def method(path,start,end):
  raw=source(path);s=raw.index(start);e=raw.index(end,s);body=raw[s:e].rstrip()+'\n';manifest.append(hashlib.sha256(body.encode()).hexdigest()+'  '+start);return body
 load=method('xbmc/cores/VideoPlayer/VideoRenderers/LinuxRendererGL.cpp','void CLinuxRendererGL::LoadPlane(','bool CLinuxRendererGL::Flush(')
 count=method('xbmc/utils/GLUtils.cpp','int KODI::UTILS::GL::glFormatElementByteCount(','uint8_t KODI::UTILS::GL::GetChannelFromARGB(')
 (a.out/'original_load_plane.inc').write_text(load);(a.out/'original_gl_byte_count.inc').write_text(count)
 base='system/shaders/GL/1.5/'
 vert,frag,output,tone=[source(base+x+'.glsl') for x in ('gl_yuv2rgb_vertex','gl_yuv2rgb_basic','gl_output','gl_tonemap')]
 # Come YUV2RGBProgressiveShader: InsertSource prima di process, AppendSource output, define dopo version.
 defines='#define XBMC_texture_rectangle 0\n#define XBMC_texture_rectangle_hack 0\n#define XBMC_STRETCH 0\n#define XBMC_YV12\n'
 def prepend(s):
  if not s.startswith('#version 150\n'):raise RuntimeError('Versione GLSL inattesa')
  return s.replace('#version 150\n','#version 150\n'+defines,1)
 if frag.count('vec4 process()')!=1:raise RuntimeError('Anchor shader inatteso')
 vert=prepend(vert);frag=prepend(frag.replace('vec4 process()',tone+'\nvec4 process()',1))+'\n'+output
 hdr='#pragma once\n'
 for name,value in [('vertex',vert),('fragment',frag)]:
  if ')KODIVIDEO"' in value:raise RuntimeError('Delimitatore GLSL')
  hdr+='inline constexpr char '+name+'[] = R"KODIVIDEO('+value+')KODIVIDEO";\n';manifest.append(hashlib.sha256(value.encode()).hexdigest()+'  progressive-'+name)
 (a.out/'original_video_shaders.hpp').write_text(hdr);(a.out/'source-proof.txt').write_text('\n'.join(manifest)+'\n')
if __name__=='__main__':main()
