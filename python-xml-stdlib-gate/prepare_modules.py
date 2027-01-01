#!/usr/bin/env python3
"""Admit only genuine configured bundled Expat and ElementTree."""
import argparse
import hashlib
from pathlib import Path
FILES={
 'Modules/pyexpat.c':'682900b399f3cfc90513e0ad8c2a34247e237d4c58f9976dfd41b7713effa21b',
 'Modules/_elementtree.c':'a026382defe90f43fe3d237baeef054a924d6178feb0d4e8078a7e5cce8eee2c',
 'Modules/expat/xmlparse.c':'483518bbd69338eefc706cd7fc0b6039df2d3e347f64097989059ed6d2385a1e',
 'Modules/expat/xmlrole.c':'6fcf8c72ac0112c1b98bd2039c632a66b4c3dc516ce7c1f981390951121ef3c0',
 'Modules/expat/xmltok.c':'1110f651bdccfa765ad3d6f3857a35887ab35fc0fe7f3f3488fde2b238b482e3',
 'Modules/expat/expat_config.h':'f17e59f9d95eeb05694c02508aa284d332616c22cbe2e6a802d8a0710310eaab',
 'Modules/Setup.stdlib.in':'09e636df1bbd8cbc84f01a1323337486d8fc39651502afad7e05b2c02a4d2abc',
}
EXCLUDED='*disabled*\n_socket _ssl _hashlib _ctypes _posixsubprocess _multiprocessing _posixshmem\n'
SETUP='*static*\npyexpat pyexpat.c\n_elementtree _elementtree.c\n'+EXCLUDED

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('build',type=Path);p.add_argument('proof',type=Path);a=p.parse_args();proof=[]
 for name,digest in FILES.items():
  if hashlib.sha256((a.source/name).read_bytes()).hexdigest()!=digest:raise ValueError('Original source hash mismatch '+name)
  proof.append(f'{digest}  {name}')
 cfg=(a.build/'config.log').read_text().splitlines();make=(a.build/'Makefile').read_text().splitlines()
 for name in ('pyexpat','_elementtree'):
  row='py_cv_module_'+name+'=yes'
  if cfg.count(row)!=1:raise ValueError('Module not configured '+name)
  proof.append(row)
 expected=['LIBEXPAT_A= Modules/expat/libexpat.a','MODULE_PYEXPAT_CFLAGS=-I$(srcdir)/Modules/expat','MODULE_PYEXPAT_LDFLAGS=-lm $(LIBEXPAT_A)','MODULE__ELEMENTTREE_CFLAGS=-I$(srcdir)/Modules/expat']
 if any(make.count(x)!=1 for x in expected):raise ValueError('Bundled Expat not genuinely configured')
 proof+=expected
 setup=a.build/'Modules/Setup.local';old=setup.read_text()
 if old not in ('# Edit this file for local setup changes\n',EXCLUDED):raise ValueError('Unexpected base setup')
 setup.write_text(SETUP)
 proof += ['old_setup_sha256='+hashlib.sha256(old.encode()).hexdigest(),'static_setup_sha256='+hashlib.sha256(SETUP.encode()).hexdigest(), 'Original bundled Expat hash salt unchanged; deterministic fixture seed only.']
 a.proof.write_text('\n'.join(proof)+'\n')

if __name__=='__main__':main()
