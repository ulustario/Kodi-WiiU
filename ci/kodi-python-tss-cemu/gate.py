#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Immutable independent native TSS gate; no Python or general pthread claim."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

CI=Path(__file__).resolve().parents[1]
LAUNCHER=CI/'cemu-verified-runtime/launcher.py'
LAUNCHER_SHA='540e5dda996a198341faae11fa65f4b1f28d3e80c1ed8093d017c0581d3178f0'
SOURCE='891fb66b5c5dcb422924a33bcd348d0beab4b2a1'
RPX_NAME='kodi-wiiu-python-tss.rpx'
RPX_SHA='43fa583b57db036bb02f115ed54a046a446659314ba4d84d78bc19727539cdcd'
RPX_BYTES=56632
PINS={'linked-symbols.txt':'5d680f351b545baf5c20037871e3c1db9bfaf2916b9c741b7a5b1a3fdac26a21','elf-header.txt':'b778a8566c48a97c520d209eaa9de60c7b6811badce437ed95a9c904567cee80','python-tss.map':'5517b5a59ca6b2d9b7c551f21cbfc3e1ef9cfe3d7f23cc32640601ae0b19cf30','source-commit.txt':'be5ab1f57f7aa5239144cb0f0454c4c18e952bc51335d6ae9896fde7e2de55c6','SHA256SUMS':'4405463c018de255939d404eaf71680c2562457e5f6ab60b998ee4555812482e'}
HOOKS=('create','set','get','delete')
EXPECTED=['KODI_PY_TSS_THREAD keys=1 records=1 cleanups=1 chained=1 separate=1 destructor_unsupported=1',
          'KODI_PY_TSS_PASS generation=1 capacity=32 collision=1 keys=0 records=0 cleanups=2',
          'KODI_PY_TSS_EXIT rc=0']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(p,digest):
    if p.is_symlink() or not p.is_file() or sha(p)!=digest:raise ValueError(f'Pin mismatch: {p.name}')
def verify(artifact):
    for name,digest in {**PINS,RPX_NAME:RPX_SHA}.items():check(artifact/name,digest)
    if (artifact/'source-commit.txt').read_text().splitlines()!=[SOURCE]:raise ValueError('source')
    if (artifact/'SHA256SUMS').read_text().splitlines()!=[RPX_SHA+'  '+RPX_NAME]:raise ValueError('manifest')
    rpx=artifact/RPX_NAME;b=rpx.read_bytes()
    if len(b)!=RPX_BYTES or b[:7]!=b'\x7fELF\1\2\1' or struct.unpack_from('>HH',b,16)!=(0xfe01,20):raise ValueError('RPX')
    entry=struct.unpack_from('>I',b,24)[0]
    if not entry:raise ValueError('entry')
    symbols=(artifact/'linked-symbols.txt').read_text()
    for hook in HOOKS:
        if len(re.findall(r'^\w+ T __syscall_tls_'+hook+r'$',symbols,re.M))!=1:raise ValueError('strong hook '+hook)
    return rpx

def classify(log):
    markers=[];last=-1;exits=[]
    for i,line in enumerate(log.splitlines()):
        if 'The title terminated the process by calling coreinit.exit(' in line:exits.append((i,line))
        if '[OSConsole] ' in line:
            p=line.split('[OSConsole] ',1)[1].strip()
            if p.startswith('KODI_PY_TSS_'):markers.append(p);last=i
    ok=markers==EXPECTED and len(exits)==1 and exits[0][0]>last and exits[0][1].endswith('coreinit.exit(0)')
    return dict(ok=bool(ok),markers=markers,guest_exit=[x[1] for x in exits])

def self_test():
    def log(rows):return '\n'.join('[OSConsole] '+x for x in rows)+'\nThe title terminated the process by calling coreinit.exit(0)'
    assert classify(log(EXPECTED))['ok']
    for i in range(len(EXPECTED)):
        assert not classify(log(EXPECTED[:i]+EXPECTED[i+1:]))['ok']
        assert not classify(log(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))['ok']
    for bad in [log(EXPECTED).replace('exit(0)','exit(1)'),log(EXPECTED).split('The title terminated')[0],log(EXPECTED).replace('records=1','records=2'),log(EXPECTED).replace('chained=1','chained=0'),log(EXPECTED).replace('cleanups=2','cleanups=1'),log(EXPECTED).replace('[OSConsole] ','',1),log(EXPECTED[::-1]),log(EXPECTED)+'\nThe title terminated the process by calling coreinit.exit(0)']:
        assert not classify(bad)['ok']
    print('KODI_PY_TSS_CLASSIFIER_SELFTEST_PASS negatives=14')

def run(a):
    check(LAUNCHER,LAUNCHER_SHA)
    sys.path.insert(0,str(LAUNCHER.parent));import launcher
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:raise ValueError('Cemu pin')
    rpx=verify(a.artifact.resolve());out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    proof=dict(source=SOURCE,rpx_sha256=RPX_SHA,launcher_sha256=LAUNCHER_SHA,mode=a.mode,cemu_sha256=a.cemu_sha,manifest_sha256=a.manifest_sha)
    (out/'input-proof.json').write_text(json.dumps(proof,indent=2))
    o=launcher.run_guest(a.package,rpx,out,a.mode,a.seconds,lambda log:bool(re.search(r'The title terminated the process by calling coreinit\.exit\(\d+\)',log)));log=o['log'];r=classify(log)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] KODI_PY_TSS_THREAD' in line)
    traps=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x];reason=o['harness_reason'];stopped=o['host_stopped_by_harness'];rc=o['host_process_rc']
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    r.update(proof,mode_verified=mode_ok,trap_diagnostics=traps,harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=r['ok'],python_runtime=False,nonnull_destructor=False)
    r['ok']=bool(r['guest_exit_verified'] and mode_ok and not traps and lifecycle_ok);r['status']='GUEST_PY_TSS_PASS' if r['ok'] else 'GUEST_PY_TSS_FAIL'
    (out/'summary.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));return r['ok']

def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--cemu-sha');p.add_argument('--manifest-sha');p.add_argument('--mode',choices=('jit','interp'));p.add_argument('--output',type=Path);p.add_argument('--seconds',type=int);a=p.parse_args()
    if a.self_test:self_test();return
    if a.verify_only:verify(a.artifact);print('KODI_PY_TSS_PIN_PASS');return
    if not all((a.package,a.artifact,a.cemu_sha,a.manifest_sha,a.mode,a.output,a.seconds)):p.error('pin richiesti')
    raise SystemExit(0 if run(a) else 1)
if __name__=='__main__':main()
