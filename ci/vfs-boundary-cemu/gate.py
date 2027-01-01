#!/usr/bin/env python3
"""Exact WUT VFS boundary evidence; no original CFile/SMB runtime claim."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/'cemu-combined-qualified'));import qualified
prior=qualified.load('strict_original_vfs',CI/'vfs-abi-cemu/gate.py','e3e79835710c308ca474d24694a4566cd61c22955874401fca08bf6f8c7981cb')
FIXTURE=prior.FIXTURE
SOURCE='49dd8dd9be9847d64aab4c4adc2f402eed1542cf'
RPX_NAME='wiiu-vfs-boundary-gate.rpx'
RPX_SHA='13d75b0124ac54767aea11ef7b43ca303e85a51ebad946232a00721af438019f'
RPX_BYTES=94387
NATIVE_PINS={
    'source-commit.txt':'c958497fc530e347bf0ecbcedd911b62b02a8879308bf0c773928ca0596ae7c3',
    'linked-symbols.txt':'ef94f71f84ad54b85079a3473ed7b5bc9225561c48846c3a88b72712498f80ef',
    'sd-fixtures.sha256':'5bd6d455d8ac8819b0fd24eb39c79a7f1623833596d4aaa494bf7b1b0dc4c822',
    'target-elf.txt':'584fa3143dcb0b932556fdb5c1ecb3abd42fe2f326a41c41d51f2aa134577695',
    'wiiu-vfs-boundary-gate.map':'d8550a9c232d7c2056af713635ec3aca90899595fcf3cea6a9163212a74a829c',
    'toolchain.txt':'87b5765acf36395fca480b9381af1aca5713a493bd0232cab6c1a060165f0089',
}
HOST_PINS={
    'host.log':'c05b4fbca6f92119f60ddf8670a872385ebe772044983ea227a2cb656c87a296',
    'collision.log':'058e13e3b865d795d569d2f16fae8b78f559fac15075b2010f222ec6c0d3c735',
}
SYMBOLS='WHBMountSdCard WHBUnmountSdCard stat fstat lseek open close read write fsync rename unlink mkdir rmdir'.split()
PREFIX='KODI_WIIU_VFS_BOUNDARY_'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def check(path,digest):
    if path.is_symlink() or not path.is_file() or sha(path)!=digest:raise ValueError('Pin non corrispondente: '+path.name)


def verify_artifacts(artifact,host):
    for path,digest in {**NATIVE_PINS,RPX_NAME:RPX_SHA}.items():check(artifact/path,digest)
    for path,digest in HOST_PINS.items():check(host/path,digest)
    if (artifact/'source-commit.txt').read_text().splitlines()!=[SOURCE]:raise ValueError('Commit non corrispondente')
    rpx=artifact/RPX_NAME;data=rpx.read_bytes()
    if len(data)!=RPX_BYTES or data[:6]!=b'\x7fELF\x01\x02' or data[16:20]!=b'\xfe\x01\x00\x14':raise ValueError('RPX formato non valido')
    if (artifact/'SHA256SUMS').read_text().splitlines()!=[RPX_SHA+'  '+RPX_NAME]:raise ValueError('Manifest RPX incoerente')
    raw=(artifact/'linked-symbols.txt').read_text().splitlines()
    if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+'+re.escape(sym),line)) for line in raw)!=1 for sym in SYMBOLS):raise ValueError('Definizioni reali mancanti')
    header=(artifact/'target-elf.txt').read_text()
    if 'ELF32' not in header or 'big endian' not in header or 'PowerPC' not in header:raise ValueError('ABI ELF incoerente')
    sd=artifact/'sd-fixtures'
    if sd.is_symlink() or not sd.is_dir() or {p.name for p in sd.iterdir()}!=set(FIXTURE):raise ValueError('Fixture SD incoerente')
    if (artifact/'sd-fixtures.sha256').read_text().splitlines()!=[digest+'  '+name for name,(_,digest) in FIXTURE.items()]:raise ValueError('Manifest fixture incoerente')
    for name,(size,digest) in FIXTURE.items():
        check(sd/name,digest)
        if (sd/name).stat().st_size!=size:raise ValueError('Dimensione fixture incoerente')
    if PREFIX+'PASS rc=0' not in (host/'host.log').read_text().splitlines() or PREFIX+'FAIL stage=mkdir_exclusive' not in (host/'collision.log').read_text():raise ValueError('Prove host mancanti')
    return rpx,sd


def classify(log):
    rows=[];exits=[]
    for i,line in enumerate(log.splitlines()):
        if '[OSConsole] ' in line:
            p=line.split('[OSConsole] ',1)[1].strip()
            if p.startswith(PREFIX):rows.append((i,p[len(PREFIX):]))
        m=re.search(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$',line)
        if m:exits.append((i,int(m[1])))
    markers=[x[1] for x in rows];stats={};seeks={};index=0;directory_fd=None
    def expect(val):
        nonlocal index
        if index>=len(markers) or markers[index]!=val:raise ValueError('Expected '+val)
        index+=1
    def match(pattern):
        nonlocal index
        m=re.fullmatch(pattern,markers[index]) if index<len(markers) else None
        if not m:raise ValueError('Expected '+pattern)
        index+=1;return m
    def stat_check(stage,regular,directory,size=None,empty=False):
        m=match(r'STAT stage='+stage+r' regular=([01]) directory=([01]) size=(-?\d+) blksize=(-?\d+) blocks=(-?\d+)')
        vals=dict(regular=int(m[1]),directory=int(m[2]),size=int(m[3]),blksize=int(m[4]),blocks=int(m[5]));stats[stage]=vals
        if (vals['regular'],vals['directory'])!=(regular,directory) or vals['size']<0 or vals['blksize']!=512 or vals['blocks']<0 or (size is not None and vals['size']!=size) or (empty and vals['blocks']!=0):raise ValueError('Invalid stat '+stage)
    def seek_check(stage):
        expect('BEFORE stage='+stage);m=match(r'SEEK stage='+stage+r' result=-1 errno=([1-9]\d*) after=123');seeks[stage]=dict(result=-1,errno=int(m[1]),after=123)
    ok=False;error=None
    try:
        expect('MOUNT actual=1');expect('BEFORE stage=sample_stat');stat_check('sample_stat',1,0,10061)
        expect('BEFORE stage=sample_fstat');stat_check('sample_fstat',1,0,10061)
        for stage in ('min_set','min_cur','min_end','over_u32'):seek_check(stage)
        expect('BEFORE stage=directory_stat');stat_check('directory_stat',0,1)
        expect('BEFORE stage=directory_open')
        if index<len(markers) and markers[index]=='BEFORE stage=directory_fstat':
            expect('BEFORE stage=directory_fstat');stat_check('directory_fstat',0,1);expect('DIRECTORY_FD supported=1');directory_fd=True
        else:
            match(r'DIRECTORY_FD supported=0 errno=[1-9]\d*');directory_fd=False
        expect('BEFORE stage=empty_fstat');stat_check('empty_fstat',1,0,0,True)
        expect('BEFORE stage=empty_stat');stat_check('empty_stat',1,0,0,True)
        stat_check('written_fstat',1,0,8)
        expect('SMALL_WRITE bytes=8 sync=1 rename=1 reopen=1 readonly_reject=1 unlink=1');expect('OWNED_CLEANUP rmdir=1');expect('UNMOUNT actual=1');expect('PASS rc=0')
        ok=index==len(markers) and len(exits)==1 and exits[0][0]>rows[-1][0] and exits[0][1]==0
    except ValueError as exc:error=str(exc)
    return dict(ok=bool(ok),markers=[PREFIX+x for x in markers],stat_observations=stats,seek_observations=seeks,directory_fd=directory_fd,actual_exits=[x[1] for x in exits],classifier_error=error,block_allocation_correctness_claim=False)


def terminal_observed(log):
    guest=[];actual=[]
    for i,line in enumerate(log.splitlines()):
        if '[OSConsole] ' in line:
            m=re.fullmatch(PREFIX+r'(?:PASS|FAIL) rc=(\d+)',line.split('[OSConsole] ',1)[1].strip())
            if m:guest.append((i,int(m[1])))
        m=re.search(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$',line)
        if m:actual.append((i,int(m[1])))
    return len(guest)==len(actual)==1 and guest[0][0]<actual[0][0] and guest[0][1]==actual[0][1]


def self_test():
    rows=['MOUNT actual=1','BEFORE stage=sample_stat','STAT stage=sample_stat regular=1 directory=0 size=10061 blksize=512 blocks=1','BEFORE stage=sample_fstat','STAT stage=sample_fstat regular=1 directory=0 size=10061 blksize=512 blocks=1']
    for stage in ('min_set','min_cur','min_end','over_u32'):rows += ['BEFORE stage='+stage,'SEEK stage='+stage+' result=-1 errno=22 after=123']
    rows += ['BEFORE stage=directory_stat','STAT stage=directory_stat regular=0 directory=1 size=0 blksize=512 blocks=0','BEFORE stage=directory_open','DIRECTORY_FD supported=0 errno=21','BEFORE stage=empty_fstat','STAT stage=empty_fstat regular=1 directory=0 size=0 blksize=512 blocks=0','BEFORE stage=empty_stat','STAT stage=empty_stat regular=1 directory=0 size=0 blksize=512 blocks=0','STAT stage=written_fstat regular=1 directory=0 size=8 blksize=512 blocks=64','SMALL_WRITE bytes=8 sync=1 rename=1 reopen=1 readonly_reject=1 unlink=1','OWNED_CLEANUP rmdir=1','UNMOUNT actual=1','PASS rc=0']
    def log(vals):return '\n'.join('[OSConsole] '+PREFIX+x for x in vals)+'\nThe title terminated the process by calling coreinit.exit(0)'
    positive=log(rows);assert classify(positive)['ok'] and terminal_observed(positive)
    i=rows.index('DIRECTORY_FD supported=0 errno=21');alt=[*rows[:i],'BEFORE stage=directory_fstat','STAT stage=directory_fstat regular=0 directory=1 size=0 blksize=512 blocks=0','DIRECTORY_FD supported=1',*rows[i+1:]]
    assert classify(log(alt))['ok'] and classify(log(alt))['directory_fd']
    for i in range(len(rows)):
        assert not classify(log(rows[:i]+rows[i+1:]))['ok']
        assert not classify(log(rows[:i]+[rows[i]]+rows[i:]))['ok']
    for bad in (positive.replace('after=123','after=0',1),positive.replace('result=-1','result=0',1),positive.replace('size=0 blksize=512 blocks=0','size=0 blksize=512 blocks=-1',1),positive.replace('stage=empty_fstat regular=1 directory=0 size=0 blksize=512 blocks=0','stage=empty_fstat regular=1 directory=0 size=0 blksize=512 blocks=1'),positive.replace('exit(0)','exit(1)'),positive.split('The title terminated')[0]):assert not classify(bad)['ok']
    failed=log([rows[0],'FAIL stage=empty_stat_blocks errno=0','UNMOUNT actual=1','FAIL rc=1']).replace('exit(0)','exit(1)')
    assert terminal_observed(failed) and not classify(failed)['ok']
    print('KODI_WIIU_VFS_BOUNDARY_CLASSIFIER_SELF_TEST_PASS')


def run(a):
    launcher=qualified.launcher(a.package);rpx,sd=verify_artifacts(a.artifact.resolve(),a.host.resolve())
    if launcher.LOCAL_FILE_SD_FIXTURE!=FIXTURE:raise ValueError('Fixture provider non corrispondente')
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    proof=dict(source=SOURCE,rpx_sha256=RPX_SHA,launcher_sha256=qualified.LAUNCHER_SHA,provider_run=qualified.RUN,provider_source=qualified.SOURCE,cemu_sha256=qualified.BINARY,manifest_sha256=qualified.MANIFEST,mode=a.mode)
    (output/'input-proof.json').write_text(json.dumps(proof,indent=2));outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,terminal_observed,sd_content=sd)
    log=outcome['log'];result=classify(log);guest_ok=result['ok'];mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] '+PREFIX in line)
    trap=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x];reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    result.update(proof,terminal_observed=terminal_observed(log),mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=guest_ok,kodi_cfile=False,smb=False,physical=False)
    result['ok']=bool(guest_ok and result['terminal_observed'] and mode_ok and not trap and lifecycle_ok);result['status']='GUEST_WIIU_VFS_BOUNDARY_PASS' if result['ok'] else 'GUEST_WIIU_VFS_BOUNDARY_FAIL'
    (output/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return result['ok']


def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--host',type=Path);p.add_argument('--output',type=Path);p.add_argument('--mode',choices=('jit','interp'));p.add_argument('--seconds',type=int);a=p.parse_args()
    if a.self_test:self_test();return
    if a.verify_only:
        if not a.artifact or not a.host:p.error('artifact e host richiesti')
        verify_artifacts(a.artifact,a.host);print('KODI_WIIU_VFS_BOUNDARY_GUEST_PIN_PASS');return
    if not all((a.package,a.artifact,a.host,a.output,a.mode,a.seconds)):p.error('pin e directory richiesti')
    raise SystemExit(0 if run(a) else 1)

if __name__=='__main__':main()
