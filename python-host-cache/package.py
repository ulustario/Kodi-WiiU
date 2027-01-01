#!/usr/bin/env python3
"""Install the exact host CPython freezer/tool archive, never a Wii U runtime."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

IMAGE='sha256:f97cca81c09ce3a24ebb34cc3e0eb515a9d0490ae3c8be6f1d8e7f4960f17170'
SOURCE_SHA512='11e06f2ffe1f66888cb5b4e9f607de815294d6863a77eda6ec6d7c724ef158df9f51881f4a956d4a6fa973c2fb6fd031d495e3496e9b0bb53793fb1cc8434c63'
INPUTS=('python-host-cache/package.py','python-host-cache/build_package.sh','python-host-cache/prove.sh','python-core-gate/build_host.sh','python-core-gate/fetch_source.sh','python-core-gate/freeze_probe.py','python-core-gate/source/offline_probe.py','python-stdlib-gate/freeze_stdlib.py','python-stdlib-gate/source/stdlib_probe.py','python-binary-stdlib-gate/freeze_binary.py','python-binary-stdlib-gate/source/binary_probe.py','python-xml-stdlib-gate/freeze_xml.py','python-xml-stdlib-gate/source/xml_probe.py')
PURE=('argparse','collections','copyreg','encodings','enum','fnmatch','functools','gettext','hashlib','ipaddress','json','keyword','operator','pathlib','re','reprlib','sysconfig','types','urllib','warnings','os','locale','codecs','stat','io','posixpath','genericpath','_collections_abc','abc','contextlib','_weakrefset','weakref','copy','linecache','tokenize','token','traceback','textwrap','string','struct','inspect','ast','dis','opcode','platform','subprocess','selectors','signal','threading','shutil','glob')
DYNAMIC=('_hashlib','_blake2','_json','_struct','math','zlib','_sha256','_sha512','binascii','_bisect','_random','_opcode','_posixsubprocess','select','fcntl','_locale')
REQUIRED_DYNAMIC={'_hashlib','_blake2','_json','_struct'}

def sha(p,kind='sha256'):
 h=hashlib.new(kind)
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
 return h.hexdigest()
def command(*args):return subprocess.check_output(args,text=True)
def executable(name):
 p=shutil.which(name)
 if not p:raise ValueError('Missing host tool '+name)
 return Path(p).resolve()
def identity(repo,pin):
 cc=executable('cc')
 return dict(schema=1,platform='x86_64-linux-gnu',image=IMAGE,version='3.11.7',source_sha512=SOURCE_SHA512,profile='relocatable-host-freezer-static-debug-stripped',configure='--disable-shared --without-ensurepip --disable-test-modules --without-pymalloc',inputs={p:sha(repo/p) for p in INPUTS},pin_sha256=sha(pin),tools={name:sha(executable(name)) for name in ('cc','c++','ar','ranlib','strip','ld','readelf','nm')},compiler=command(str(cc),'--version').splitlines()[0],compiler_backend_sha256=sha(Path(command(str(cc),'-print-prog-name=cc1').strip())),libc_sha256=sha(Path(command(str(cc),'-print-file-name=libc.so.6').strip())),libgcc_sha256=sha(Path(command(str(cc),'-print-libgcc-file-name').strip())))

def file_map(package):
 rows={}
 for p in sorted(package.rglob('*')):
  if p.is_symlink():raise ValueError('Unwanted symbolic link '+str(p))
  if not p.is_file():continue
  n=p.relative_to(package).as_posix()
  if n=='manifest.json':continue
  if n not in {'bin/python3.11','lib/libpython3.11.a','include/pyconfig.h','CPython-LICENSE','PYTHON3-VERSION'} and not (n.startswith('include/') and n.endswith('.h')) and not (n.startswith('lib/python3.11/') and n.endswith(('.py','.so'))):raise ValueError('Unexpected host payload '+n)
  rows[n]=dict(size=p.stat().st_size,sha256=sha(p))
 return rows

def archive_proof(lib):
 h=command('readelf','-h',str(lib));g=lambda k:re.findall(r'^\s*'+k+r':\s*(.*?)$',h,re.M)
 c,d,m=g('Class'),g('Data'),g('Machine')
 if len(c)!=146 or set(c)!={'ELF64'} or len(d)!=146 or any('little endian' not in x for x in d) or len(m)!=146 or set(m)!={'Advanced Micro Devices X86-64'}:raise ValueError('Unexpected host base ABI')
 names=command('ar','t',str(lib)).splitlines()
 if len(names)!=len(set(names)) or len(names)!=146 or names.count('config.o')!=1:raise ValueError('Host member mismatch')
 return names

def deps(path):
 rows={}
 for line in command('ldd',str(path)).splitlines():
  if 'not found' in line:raise ValueError('Missing host dependency '+line)
  m=re.search(r'(?:=>\s+)?(/[^\s]+)\s+\(',line)
  if m:rows[m.group(1)]=sha(Path(m.group(1)))
 return rows

def native_deps(package):
 return {p.relative_to(package).as_posix():deps(p) for p in (package/'bin/python3.11',*sorted((package/'lib/python3.11/lib-dynload').glob('*.so')))}

def verify(package,expected,manifest_sha):
 m=package/'manifest.json'
 if sha(m)!=manifest_sha:raise ValueError('Manifest hash mismatch')
 data=json.loads(m.read_text())
 if data['identity']!=expected or data['files']!=file_map(package) or data['members']!=archive_proof(package/'lib/libpython3.11.a') or data['runtime_deps']!=native_deps(package):raise ValueError('Host package identity or payload mismatch')
 return data

def install(a,expected):
 if a.package.exists():raise ValueError('Existing package directory')
 if sha(a.source.parent/'Python-3.11.7.tar.xz','sha512')!=SOURCE_SHA512:raise ValueError('Source archive mismatch')
 p=a.package;lib=p/'lib/python3.11';(lib/'lib-dynload').mkdir(parents=True);(p/'bin').mkdir();(p/'include').mkdir()
 shutil.copyfile(a.build/'python',p/'bin/python3.11');(p/'bin/python3.11').chmod(0o755)
 shutil.copyfile(a.build/'libpython3.11.a',p/'lib/libpython3.11.a')
 for x in (p/'bin/python3.11',p/'lib/libpython3.11.a'):subprocess.run(['strip','--strip-debug',str(x)],check=True)
 for name in PURE:
  one=a.source/'Lib'/(name+'.py');folder=a.source/'Lib'/name
  if one.is_file():shutil.copyfile(one,lib/one.name)
  elif folder.is_dir():
   for x in sorted(folder.rglob('*.py')):
    q=lib/x.relative_to(a.source/'Lib');q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(x,q)
  else:raise ValueError('Missing standard build module '+name)
 dyn=a.build/(a.build/'pybuilddir.txt').read_text().strip();present=set()
 for name in DYNAMIC:
  files=list(dyn.glob(name+'.*.so'))
  if len(files)>1:raise ValueError('Ambiguous host extension '+name)
  if files:
   x=files[0];q=lib/'lib-dynload'/x.name;shutil.copyfile(x,q);subprocess.run(['strip','--strip-debug',str(q)],check=True);present.add(name)
 if not REQUIRED_DYNAMIC<=present:raise ValueError('Missing original freezer extension')
 configs=list(dyn.glob('_sysconfigdata_*.py'))
 if len(configs)!=1:raise ValueError('Host sysconfig identity mismatch')
 shutil.copyfile(configs[0],lib/configs[0].name)
 for x in sorted((a.source/'Include').rglob('*.h')):
  q=p/'include'/x.relative_to(a.source/'Include');q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(x,q)
 shutil.copyfile(a.build/'pyconfig.h',p/'include/pyconfig.h');shutil.copyfile(a.source/'LICENSE',p/'CPython-LICENSE');shutil.copyfile(a.pin,p/'PYTHON3-VERSION')
 data=dict(identity=expected,producer_commit=a.commit,files=file_map(p),members=archive_proof(p/'lib/libpython3.11.a'),runtime_deps=native_deps(p));mp=p/'manifest.json';mp.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
 verify(p,expected,sha(mp));print('KODI_PY_HOST_CACHE_BUILD_ONLY', 'manifest='+sha(mp),'files='+str(len(data['files'])),'bytes='+str(sum(x['size'] for x in data['files'].values())))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('install','verify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--pin',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--source',type=Path);p.add_argument('--build',type=Path);p.add_argument('--commit');p.add_argument('--manifest-sha');a=p.parse_args();expected=identity(a.repo,a.pin)
 if a.mode=='install':install(a,expected);return
 verify(a.package,expected,a.manifest_sha);print('KODI_PY_HOST_CACHE_PIN_PASS',a.manifest_sha)
if __name__=='__main__':main()
