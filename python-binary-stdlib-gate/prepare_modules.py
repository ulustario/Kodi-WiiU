#!/usr/bin/env python3
"""Admit only genuine configured CPython _struct and _json as static modules."""
import argparse
import hashlib
from pathlib import Path

FILES={'Modules/_struct.c':'48b3c6bb7d3f05adeb44bb07ebe1917955812d526233faada9fd429cf2421a8b',
       'Modules/_json.c':'4de78eb637b6682a954b1651d5b8b7275a6862ca1bdab54d5e45598052f2c9b4',
       'Modules/Setup.stdlib.in':'09e636df1bbd8cbc84f01a1323337486d8fc39651502afad7e05b2c02a4d2abc'}
EXCLUDED='*disabled*\n_socket _ssl _hashlib _ctypes _posixsubprocess _multiprocessing _posixshmem\n'
SETUP='*static*\n_struct _struct.c\n_json _json.c\n'+EXCLUDED


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('build',type=Path);p.add_argument('proof',type=Path);a=p.parse_args()
    proof=[]
    for path,digest in FILES.items():
        data=(a.source/path).read_bytes()
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Original source hash mismatch '+path)
        proof.append(f'{digest}  {path}')
    cfg=(a.build/'config.log').read_text().splitlines()
    for module in ('_struct','_json'):
        state='py_cv_module_'+module+'=yes'
        if cfg.count(state)!=1:raise ValueError('Module not genuinely configured '+module)
        proof.append(state)
    setup=a.build/'Modules/Setup.local';old=setup.read_text()
    # Host configure creates the standard comment; prior target build has
    # the exact explicitly disabled modules. No stale/local overrides allowed.
    if old not in ('# Edit this file for local setup changes\n',EXCLUDED):raise ValueError('Unexpected original Setup.local')
    setup.write_text(SETUP)
    proof += ['old_setup_sha256='+hashlib.sha256(old.encode()).hexdigest(),'static_setup_sha256='+hashlib.sha256(SETUP.encode()).hexdigest(),
              'Admitted original _struct.c and _json.c only; network/security-sensitive exclusions unchanged.']
    a.proof.write_text('\n'.join(proof)+'\n')

if __name__=='__main__':main()
