#!/usr/bin/env python3
"""Immutable real mounted WUT filesystem gate; no Kodi CFile/SMB claim."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

CI=Path(__file__).resolve().parents[1]
LAUNCHER=CI/'cemu-verified-runtime/launcher.py'
LAUNCHER_SHA='540e5dda996a198341faae11fa65f4b1f28d3e80c1ed8093d017c0581d3178f0'
SOURCE='e35819439a66d1315b14e2a4e29848a53c92cc0b'
RPX_NAME='wiiu-vfs-abi-gate.rpx'
RPX_SHA='11424a6f0d9af550551313ff70d272ef4a6118936e0d25fc1f7afde0aedc784a'
RPX_BYTES=95184
NATIVE_PINS={
    'capabilities.txt':'7cf7cfd9541c3e56e063ef581a9d2e7cfe92e371203daf7e1b0ea48bcaa2be47',
    'linked-symbols.txt':'71f16405ef5de70c2c478a262d5c985d5ac9d886ae54d74d77d5af19518869e9',
    'source-commit.txt':'759d7eb6161f499da3a6368c3ea7343dbf33cce60b2692a27f5e56320e01ccbb',
    'sd-fixtures.sha256':'5bd6d455d8ac8819b0fd24eb39c79a7f1623833596d4aaa494bf7b1b0dc4c822',
    'required-elf.txt':'0e15ebcbf933533e8811f90ff6758f57becce67ce6d9487ecb808d4c68bf7102',
    'target-elf.txt':'c0945ab9f26edb50821acdbbad51362c1bcfaada152fd20d1b42ad5425967146',
    'wiiu-vfs-abi-gate.map':'2d52b7b39db6772ad8f7a3ffd99528cee664f3c4c6198b6dd2d3c3973eb02df2',
    RPX_NAME:RPX_SHA,
}
HOST_PINS={
    'host.log':'53a7bdf36662ade94828ff1844d40bdeff847fa95b454f4af22f32457c096c8d',
    'negative.log':'bb02a05071bc9f44066eb0b433a35184a9253460fcff64502fb4666d2a620ba7',
    'collision.log':'108e3ff29a05c9fc7afc27b7e07312c7f92212b57db04100070ee8cef6dbddf3',
}
SYMBOLS='stat fstat lseek open close read write fsync ftruncate rename unlink opendir readdir closedir mkdir rmdir'.split()
PREFIX='KODI_WIIU_VFS_'
FIXTURE={
    'sample.mp4':(10061,'6c0b60742cb199f82d435c61f5524b6c3e76b6d4e0d082ddb687ddcd4cd2dbbb'),
    'tiny.mp4':(4,'8950abfda7b727630760dd35bcf5c3daa7631aff223a90f7728c0d2521dde10c'),
    'malformed.mp4':(64,'be4d3ed1fc5f5cfa00735b28605a975f3293fa235d23abb1d9dea380fba0fb87'),
    'oversize.mp4':(16777217,'1003b1b5dc078189799a1216ce0f9fbcebb94e8b6b83c58c4b03345f07f94ced'),
}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def check(path,digest):
    if path.is_symlink() or not path.is_file() or sha(path)!=digest:raise ValueError('Pin non corrispondente: '+path.name)
check(LAUNCHER,LAUNCHER_SHA)


def verify_artifacts(artifact,host):
    for path,digest in NATIVE_PINS.items():check(artifact/path,digest)
    for path,digest in HOST_PINS.items():check(host/path,digest)
    if (artifact/'source-commit.txt').read_text().splitlines()!=[SOURCE]:raise ValueError('Commit non corrispondente')
    rpx=artifact/RPX_NAME;data=rpx.read_bytes()
    if len(data)!=RPX_BYTES or data[:6]!=b'\x7fELF\x01\x02' or data[16:20]!=b'\xfe\x01\x00\x14':raise ValueError('RPX formato non valido')
    if (artifact/'SHA256SUMS').read_text().splitlines()!=[RPX_SHA+'  '+RPX_NAME]:raise ValueError('Manifest RPX incoerente')
    caps=(artifact/'capabilities.txt').read_text().splitlines()
    expected=[PREFIX+'REQUIRED_LINK_PASS '+'/' .join(SYMBOLS)+' off_t64 stat_size64 ssize32']
    expected += [PREFIX+'OPTIONAL_LINK '+key+'='+state for key,state in (('stat64','unavailable'),('fstat64','unavailable'),('lseek64','unavailable'),('ioctl','available'),('posix_fadvise','unavailable'),('fdatasync','unavailable'))]
    if caps!=expected:raise ValueError('Capacita link incoerenti')
    defined=(artifact/'linked-symbols.txt').read_text().splitlines()
    if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+'+re.escape(sym),line)) for line in defined)!=1 for sym in ['WHBMountSdCard','WHBUnmountSdCard',*SYMBOLS]):raise ValueError('Definizioni reali mancanti')
    for name in ('required-elf.txt','target-elf.txt'):
        h=(artifact/name).read_text()
        if 'ELF32' not in h or 'big endian' not in h or 'PowerPC' not in h:raise ValueError('ABI ELF incoerente')
    sd=artifact/'sd-fixtures'
    if sd.is_symlink() or not sd.is_dir() or {p.name for p in sd.iterdir()}!=set(FIXTURE):raise ValueError('Fixture SD incoerente')
    if (artifact/'sd-fixtures.sha256').read_text().splitlines()!=[digest+'  '+name for name,(_,digest) in FIXTURE.items()]:raise ValueError('Manifest fixture incoerente')
    for name,(size,digest) in FIXTURE.items():
        check(sd/name,digest)
        if (sd/name).stat().st_size!=size:raise ValueError('Dimensione fixture incoerente')
    if (host/'host.log').read_text().splitlines()!=[
        PREFIX+'ABI off_t=8 stat_size=8 ssize_t=8',PREFIX+'DIRECTORY sample=1 stat_size=10061',
        PREFIX+'READ bytes=10061 crc=d764e49b seek=1 eof=1 negative_seek=1',PREFIX+'FAR_SEEK accepted=1 eof=1',
        PREFIX+'WRITE bytes=64 truncate=31 sync=1 rename=1 reopen=1 unlink=1 rmdir=1',PREFIX+'PASS rc=0']:
        raise ValueError('Prova host non corrispondente')
    if PREFIX+'FAIL rc=1' not in (host/'negative.log').read_text() or PREFIX+'FAIL stage=mkdir_exclusive' not in (host/'collision.log').read_text():raise ValueError('Prove negative mancanti')
    return rpx,sd


def classify(log):
    rows=[];exits=[]
    for i,line in enumerate(log.splitlines()):
        if '[OSConsole] ' in line:
            p=line.split('[OSConsole] ',1)[1].strip()
            if p.startswith(PREFIX):rows.append((i,p))
        x=re.search(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$',line)
        if x:exits.append((i,int(x.group(1))))
    markers=[x[1] for x in rows]
    expected=[PREFIX+'MOUNT actual=1',PREFIX+'ABI off_t=8 stat_size=8 ssize_t=4',PREFIX+'DIRECTORY sample=1 stat_size=10061',
        PREFIX+'READ bytes=10061 crc=d764e49b seek=1 eof=1 negative_seek=1',None,
        PREFIX+'WRITE bytes=64 truncate=31 sync=1 rename=1 reopen=1 unlink=1 rmdir=1',PREFIX+'UNMOUNT actual=1',PREFIX+'PASS rc=0']
    far=None;ok=False
    if len(markers)==len(expected):
        x=markers[4]
        if x==PREFIX+'FAR_SEEK accepted=1 eof=1':far=dict(accepted=True)
        else:
            m=re.fullmatch(PREFIX+r'FAR_SEEK accepted=0 errno=([1-9]\d*)',x)
            if m:far=dict(accepted=False,errno=int(m.group(1)))
        ok=far is not None and all(a is None or a==b for a,b in zip(expected,markers))
    complete=bool(ok and len(exits)==1 and exits[0][1]==0 and exits[0][0]>rows[-1][0])
    return dict(ok=complete,markers=markers,far_seek=far,actual_exits=[x[1] for x in exits])


def terminal_observed(log):
    rows=log.splitlines();guest=[];actual=[]
    for i,line in enumerate(rows):
        if '[OSConsole] ' in line:
            m=re.fullmatch(PREFIX+r'(?:PASS|FAIL) rc=(\d+)',line.split('[OSConsole] ',1)[1].strip())
            if m:guest.append((i,int(m.group(1))))
        m=re.search(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$',line)
        if m:actual.append((i,int(m.group(1))))
    return len(guest)==len(actual)==1 and guest[0][0]<actual[0][0] and guest[0][1]==actual[0][1]


def self_test():
    payloads=['MOUNT actual=1','ABI off_t=8 stat_size=8 ssize_t=4','DIRECTORY sample=1 stat_size=10061','READ bytes=10061 crc=d764e49b seek=1 eof=1 negative_seek=1',
        'FAR_SEEK accepted=1 eof=1','WRITE bytes=64 truncate=31 sync=1 rename=1 reopen=1 unlink=1 rmdir=1','UNMOUNT actual=1','PASS rc=0']
    def log(vals):return '\n'.join('[OSConsole] '+PREFIX+x for x in vals)+'\nThe title terminated the process by calling coreinit.exit(0)'
    good=log(payloads);assert classify(good)['ok'] and terminal_observed(good)
    denied=log([*payloads[:4],'FAR_SEEK accepted=0 errno=22',*payloads[5:]])
    assert classify(denied)['ok'] and not classify(denied)['far_seek']['accepted']
    for i in range(len(payloads)):
        assert not classify(log(payloads[:i]+payloads[i+1:]))['ok']
        assert not classify(log(payloads[:i]+[payloads[i]]+payloads[i:]))['ok']
    for bad in (good.replace('d764e49b','00000000'),good.replace('ssize_t=4','ssize_t=8'),good.replace('exit(0)','exit(1)'),good.replace('UNMOUNT actual=1','UNMOUNT actual=0'),denied.replace('errno=22','errno=0'),good.replace('[OSConsole] ','',1),good.split('The title terminated')[0],log([*payloads[:5],payloads[6],payloads[5],payloads[7]])):
        assert not classify(bad)['ok']
    fail=log(['MOUNT actual=1','FAIL stage=write_sync errno=5','UNMOUNT actual=1','FAIL rc=1']).replace('exit(0)','exit(1)')
    assert terminal_observed(fail) and not classify(fail)['ok']
    print('KODI_WIIU_VFS_GUEST_CLASSIFIER_SELF_TEST_PASS')


def run(a):
    sys.path.insert(0,str(LAUNCHER.parent));import launcher
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA or launcher.LOCAL_FILE_SD_FIXTURE!=FIXTURE:raise ValueError('Provider/fixture non corrispondenti')
    rpx,sd=verify_artifacts(a.artifact.resolve(),a.host.resolve());output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    proof=dict(source=SOURCE,rpx_sha256=RPX_SHA,launcher_sha256=LAUNCHER_SHA,cemu_sha256=a.cemu_sha,manifest_sha256=a.manifest_sha,mode=a.mode)
    (output/'input-proof.json').write_text(json.dumps(proof,indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,terminal_observed,sd_content=sd)
    log=outcome['log'];result=classify(log);guest_ok=result['ok']
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] '+PREFIX in line)
    trap=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x]
    reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    result.update(proof,terminal_observed=terminal_observed(log),mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=guest_ok,kodi_cfile=False,smb=False,physical=False)
    result['ok']=bool(guest_ok and result['terminal_observed'] and mode_ok and not trap and lifecycle_ok)
    result['status']='GUEST_WIIU_VFS_PASS' if result['ok'] else 'GUEST_WIIU_VFS_FAIL'
    (output/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return result['ok']


def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true')
    p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--host',type=Path);p.add_argument('--output',type=Path)
    p.add_argument('--cemu-sha');p.add_argument('--manifest-sha');p.add_argument('--mode',choices=('jit','interp'));p.add_argument('--seconds',type=int)
    a=p.parse_args()
    if a.self_test:self_test();return
    if a.verify_only:
        if not a.artifact or not a.host:p.error('artifact e host richiesti')
        verify_artifacts(a.artifact,a.host);print('KODI_WIIU_VFS_GUEST_PIN_PASS');return
    if not all((a.package,a.artifact,a.host,a.output,a.cemu_sha,a.manifest_sha,a.mode,a.seconds)):p.error('pin e directory richiesti')
    raise SystemExit(0 if run(a) else 1)

if __name__=='__main__':main()
