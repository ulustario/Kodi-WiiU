#!/usr/bin/env python3
"""Install or verify only the reusable native CPython base package."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

IMAGE='sha256:f97cca81c09ce3a24ebb34cc3e0eb515a9d0490ae3c8be6f1d8e7f4960f17170'
SOURCE_SHA512='11e06f2ffe1f66888cb5b4e9f607de815294d6863a77eda6ec6d7c724ef158df9f51881f4a956d4a6fa973c2fb6fd031d495e3496e9b0bb53793fb1cc8434c63'
INPUTS=('python-core-gate/build_native.sh','python-core-gate/build_host.sh','python-core-gate/fetch_source.sh','python-core-gate/prepare_cross.py','python-core-cache/package.py')
CONFIGURE='--host=powerpc-eabi --disable-shared --without-ensurepip --disable-test-modules --without-pymalloc --disable-ipv6 --without-system-expat'
FLAGS='-O2 -g0 -ffunction-sections -fdata-sections -mcpu=750 -meabi -mhard-float -D__WIIU__'
EXCLUDED={'PyInit__ssl','PyInit__socket','PyInit__hashlib','PyInit__ctypes','PyInit__posixsubprocess','PyInit__multiprocessing','PyInit__posixshmem','PyInit__struct','PyInit__json','PyInit_pyexpat','PyInit__elementtree'}

def sha(path,kind='sha256'):
    h=hashlib.new(kind)
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):h.update(block)
    return h.hexdigest()

def cmd(*args):return subprocess.check_output(args,text=True)

def identity(repo,pin,compiler,wut):
    p=Path(compiler)
    return dict(schema=1,image=IMAGE,source_sha512=SOURCE_SHA512,version='3.11.7',configure=CONFIGURE,flags=FLAGS,link='-specs=WUT/share/wut.specs -LWUT/lib -lwut -lm',module_profile='core-offline',
                inputs={x:sha(repo/x) for x in INPUTS},kodi_pin_sha256=sha(pin),
                compiler=cmd(str(p)+'-gcc','--version').splitlines()[0],compiler_sha256=sha(Path(str(p)+'-gcc')),
                compiler_backend_sha256=sha(Path(cmd(str(p)+'-gcc','-print-prog-name=cc1').strip())),
                libc_sha256=sha(Path(cmd(str(p)+'-gcc','-print-file-name=libc.a').strip())),libgcc_sha256=sha(Path(cmd(str(p)+'-gcc','-print-libgcc-file-name').strip())),ar_sha256=sha(Path(str(p)+'-ar')),ranlib_sha256=sha(Path(str(p)+'-ranlib')),wut_lib_sha256=sha(wut/'lib/libwut.a'),wut_specs_sha256=sha(wut/'share/wut.specs'))

def file_map(package):
    rows={}
    for p in sorted(package.rglob('*')):
        if p.is_symlink():raise ValueError('Symlink forbidden '+str(p))
        if p.is_file():
            name=p.relative_to(package).as_posix()
            if name=='manifest.json':continue
            if name not in {'lib/libpython3.11.a','include/pyconfig.h','CPython-LICENSE','PYTHON3-VERSION'} and not (name.startswith('include/') and name.endswith('.h')):raise ValueError('Unexpected packaged input '+name)
            rows[name]=dict(size=p.stat().st_size,sha256=sha(p))
    return rows

def archive_proof(lib,compiler):
    h=cmd(compiler+'-readelf','-h',str(lib));g=lambda k:re.findall(r'^\s*'+k+r':\s*(.*?)$',h,re.M)
    classes,endian,machines=g('Class'),g('Data'),g('Machine')
    if len(classes)!=145 or set(classes)!={'ELF32'} or len(endian)!=145 or any('big endian' not in x for x in endian) or len(machines)!=145 or set(machines)!={'PowerPC'}:raise ValueError('Not the exact base PPC32 BE member ABI')
    names=cmd(compiler+'-ar','t',str(lib)).splitlines()
    if len(names)!=145 or len(set(names))!=145 or names.count('config.o')!=1:raise ValueError('Unexpected base archive membership')
    raw=cmd(compiler+'-nm','--defined-only',str(lib)).splitlines();symbols={x.split()[-1] for x in raw if x.split()}
    if EXCLUDED & symbols or not {'Py_PreInitialize','Py_InitializeFromConfig','Py_FinalizeEx','_PyImport_Inittab'}<=symbols:raise ValueError('Unexpected base symbol profile')
    return names

def verify(package,expected,compiler,manifest_sha):
    mp=package/'manifest.json'
    if not re.fullmatch('[0-9a-f]{64}',manifest_sha) or sha(mp)!=manifest_sha:raise ValueError('Qualified manifest hash mismatch')
    m=json.loads(mp.read_text());files=file_map(package)
    if m['identity']!=expected or m['files']!=files:raise ValueError('Package identity/payload mismatch')
    if m['members']!=archive_proof(package/'lib/libpython3.11.a',compiler):raise ValueError('Archive membership mismatch')
    return m

def fresh_config(package,source,target):
    if sha(target/'pyconfig.h')!=sha(package/'include/pyconfig.h'):raise ValueError('Fresh configure differs from qualified pyconfig')
    original={p.relative_to(source/'Include').as_posix():sha(p) for p in (source/'Include').rglob('*.h')}
    installed={p.relative_to(package/'include').as_posix():sha(p) for p in (package/'include').rglob('*.h') if p.name!='pyconfig.h'}
    if original!=installed:raise ValueError('Prepared source headers differ from qualified headers')

def install(a,expected):
    if a.package.exists():raise ValueError('Refuse replacing an existing package')
    package=a.package;package.mkdir(parents=True);(package/'lib').mkdir();(package/'include').mkdir()
    if sha(a.source.parent/'Python-3.11.7.tar.xz','sha512')!=SOURCE_SHA512:raise ValueError('Original source archive mismatch')
    for p in sorted((a.source/'Include').rglob('*.h')):
        if p.is_symlink():raise ValueError('Unexpected header symlink')
        q=package/'include'/p.relative_to(a.source/'Include');q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
    shutil.copyfile(a.target/'pyconfig.h',package/'include/pyconfig.h')
    shutil.copyfile(a.target/'libpython3.11.a',package/'lib/libpython3.11.a')
    shutil.copyfile(a.source/'LICENSE',package/'CPython-LICENSE');shutil.copyfile(a.pin,package/'PYTHON3-VERSION')
    members=archive_proof(package/'lib/libpython3.11.a',a.compiler)
    m=dict(identity=expected,producer_commit=a.commit,files=file_map(package),members=members)
    mp=package/'manifest.json';mp.write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
    verify(package,expected,a.compiler,sha(mp));fresh_config(package,a.source,a.target)
    print('KODI_PY_BASE_CACHE_PACKAGE_NATIVE_ONLY', 'manifest='+sha(mp),'files='+str(len(m['files'])),'bytes='+str(sum(x['size'] for x in m['files'].values())))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('identity','install','verify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--pin',type=Path,required=True);p.add_argument('--compiler',required=True);p.add_argument('--wut',type=Path,required=True);p.add_argument('--source',type=Path);p.add_argument('--target',type=Path);p.add_argument('--package',type=Path);p.add_argument('--commit');p.add_argument('--manifest-sha');a=p.parse_args();expected=identity(a.repo,a.pin,a.compiler,a.wut)
    if a.mode=='identity':print(hashlib.sha256(json.dumps(expected,sort_keys=True,separators=(',',':')).encode()).hexdigest());return
    if a.mode=='install':install(a,expected);return
    m=verify(a.package,expected,a.compiler,a.manifest_sha)
    if (a.source is None)!=(a.target is None):raise ValueError('Both fresh source and target required')
    if a.source is not None:fresh_config(a.package,a.source,a.target)
    print('KODI_PY_BASE_CACHE_VERIFIED',a.manifest_sha,len(m['members']))

if __name__=='__main__':main()
