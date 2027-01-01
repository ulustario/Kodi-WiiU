#!/usr/bin/env python3
"""Private copy extension, prove all unrelated archive member bytes unchanged."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def command(*args):return subprocess.check_output(args)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('ar');p.add_argument('base',type=Path);p.add_argument('build',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 if a.output.exists() or a.base.resolve()==a.output.resolve():raise ValueError('Refuse replacing cache or existing private archive')
 before=sha(a.base);members=lambda path:command(a.ar,'t',str(path)).decode().splitlines();orig=members(a.base)
 if len(orig)!=len(set(orig)) or orig.count('config.o')!=1 or {'pyexpat.o','_elementtree.o'} & set(orig):raise ValueError('Unexpected base membership')
 def member_sha(path,name):return hashlib.sha256(command(a.ar,'p',str(path),name)).hexdigest()
 old={n:member_sha(a.base,n) for n in orig}
 shutil.copyfile(a.base,a.output)
 new_objects=[a.build/'Modules'/name for name in ('config.o','pyexpat.o','_elementtree.o')]
 subprocess.run([a.ar,'rcs',str(a.output),*map(str,new_objects)],check=True)
 new=members(a.output)
 if new!=orig+['pyexpat.o','_elementtree.o']:raise ValueError('Unexpected private archive layout')
 changed=[n for n in orig if member_sha(a.output,n)!=old[n]]
 if changed!=['config.o'] or any(member_sha(a.output,path.name)!=sha(path) for path in new_objects) or sha(a.base)!=before:raise ValueError('Unexpected base or member modification')
 print(f'KODI_PY_CACHE_PRIVATE_ARCHIVE_PASS base_members={len(orig)} new_members={len(new)} changed_prior=1 added=2 cache_sha256={before} private_sha256={sha(a.output)}')
if __name__=='__main__':main()
