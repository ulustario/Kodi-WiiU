#!/usr/bin/env python3
"""Same strict native boundary with actual corrected WUT logical block estimate."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/'cemu-combined-qualified'));import qualified
strict=qualified.load('strict_boundary',CI/'vfs-boundary-cemu/gate.py','9433d98a049f8cd031684b309e8990e0a57bd6672e70e28f9f9fe2537133d366')
FIXTURE=strict.FIXTURE
SOURCE='85ebf84729029adfb721d6c02e30f566be352b8c'
RPX_NAME='wiiu-vfs-boundary-statfix.rpx'
RPX_SHA='fef4f15dcae22749076e48663b15f83a4b3406ba9b227f1feb3ef2fe88d7ce03'
RPX_BYTES=93717
NATIVE_PINS={
    'source-commit.txt':'d8b3a9ddb096c98aa8b1d6062c0195deaf17d018c48403a1a4e24f132282f96d',
    'source-proof.txt':'3a3012d91aa9f95943a7234d6f2f799e791d6f056bf91c3e34609bf06898a5be',
    'wut-stat.patch':'7e54751c3194f083934059cf6dd72c09e01d99664f744d9c01b63fdea0004929',
    'stat-original-assignment.txt':'d56ece8d47880a2d940072ad40291bb7c1c56df842564adf179f2a01066832ef',
    'stat-corrected-assignment.txt':'d5be14f0aa3d0e48984ac0a77c9c81cdf91a2b889011baa3ff0503fb358f273b',
    'WUT-LICENSE.txt':'61b4a8df7082243224f15eb3d7f799aa0c71d774de6d7db879a43cef4e579d64',
    'abi-source-proof.txt':'e8b59b6346799dd1e87f07b6524fe1b6605e7ca834a3fdff572cc35948eebc1c',
    'linked-symbols.txt':'87fb2c10143324806ef622c463ac9ea34d1f9b306fef097e6258d7663c1f9180',
    'wut-original-archive-symbols.txt':'8f71512201e8567b03e8a89be5b613ccafeefb59437f43dc1beaa9d119b7935e',
    'corrected-linked-object.txt':'5dc5b75008728b4dc6a990dfb7061610c1c8f17ce39a2602aa0a725a42862136',
    'wiiu-vfs-boundary-statfix.map':'480acc288e08d2df84111906d04e9d781e837038d83c116d7f9c6ce424f18c84',
    'target-elf.txt':'865fb7d4a707b83ab62f3a599ef7f899dc764146ecf2f10a2a00e80df906d942',
    'toolchain.txt':'87b5765acf36395fca480b9381af1aca5713a493bd0232cab6c1a060165f0089',
    'sd-fixtures.sha256':'5bd6d455d8ac8819b0fd24eb39c79a7f1623833596d4aaa494bf7b1b0dc4c822',
}
HOST_PINS={
    'source-proof.txt':'3a3012d91aa9f95943a7234d6f2f799e791d6f056bf91c3e34609bf06898a5be',
    'wut-stat.patch':'7e54751c3194f083934059cf6dd72c09e01d99664f744d9c01b63fdea0004929',
    'stat-original-assignment.txt':'d56ece8d47880a2d940072ad40291bb7c1c56df842564adf179f2a01066832ef',
    'stat-corrected-assignment.txt':'d5be14f0aa3d0e48984ac0a77c9c81cdf91a2b889011baa3ff0503fb358f273b',
    'WUT-LICENSE.txt':'61b4a8df7082243224f15eb3d7f799aa0c71d774de6d7db879a43cef4e579d64',
    'host-proof.log':'e94cc497a4386235e8b78ffc80a7f2dccee5d35d174e0af28dd57356a368b39c',
    'host-old-zero.log':'42d811f5c2d16089bbd81dbe34f69cc499b45ec24ee62b489d74c30e49be6264',
}
SYMBOLS='__wut_fsa_translate_stat __wut_fsa_translate_stat_mode __wut_fsa_translate_error WHBMountSdCard WHBUnmountSdCard stat fstat lseek open close read write fsync rename unlink mkdir rmdir'.split()


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def check(path,digest):
    if path.is_symlink() or not path.is_file() or sha(path)!=digest:raise ValueError('Pin non corrispondente: '+path.name)


def verify_artifacts(artifact,host):
    for path,digest in {**NATIVE_PINS,RPX_NAME:RPX_SHA}.items():check(artifact/path,digest)
    for path,digest in HOST_PINS.items():check(host/path,digest)
    if (artifact/'source-commit.txt').read_text().splitlines()!=[SOURCE]:raise ValueError('Commit non corrispondente')
    for name in ('source-proof.txt','wut-stat.patch','stat-original-assignment.txt','stat-corrected-assignment.txt','WUT-LICENSE.txt'):
        if sha(artifact/name)!=sha(host/name):raise ValueError('Provenienza sorgente non corrispondente')
    source=(artifact/'source-proof.txt').read_text().splitlines()
    if source[0]!='source=0e216c360a305f2fa9ff7eca948132204bfc13ae' or source.count('patched_unit_sha256=ec83d65fa804ce8853bf3935268aefbc7b4295a4271d34b1edce4cf993acc0f8')!=1:raise ValueError('Sorgente WUT non corrispondente')
    if (artifact/'stat-corrected-assignment.txt').read_text().splitlines()!=['   // Logical-size estimate only: actual allocation metadata is not reliably available.','   posStat->st_blocks  = posStat->st_size / 512 + (posStat->st_size % 512 != 0);']:raise ValueError('Correzione stat non corrispondente')
    if (host/'host-proof.log').read_text().splitlines()!=['KODI_WUT_STAT_HOST_OLD_OBSERVED sample=1 written8=64','KODI_WUT_STAT_HOST_FIXED_PASS zero=0 sample=20 written8=1 max=8388608 cases=8'] or 'runtime error: division by zero' not in (host/'host-old-zero.log').read_text():raise ValueError('Prova UBSan reale non corrispondente')
    rpx=artifact/RPX_NAME;d=rpx.read_bytes()
    if len(d)!=RPX_BYTES or d[:6]!=b'\x7fELF\x01\x02' or d[16:20]!=b'\xfe\x01\x00\x14':raise ValueError('RPX formato non valido')
    if (artifact/'SHA256SUMS').read_text().splitlines()!=[RPX_SHA+'  '+RPX_NAME]:raise ValueError('Manifest RPX incoerente')
    raw=(artifact/'linked-symbols.txt').read_text().splitlines();orig=(artifact/'wut-original-archive-symbols.txt').read_text().splitlines()
    if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+'+re.escape(sym),line)) for line in raw)!=1 for sym in SYMBOLS):raise ValueError('Definizioni reali mancanti')
    if not any(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+__wut_fsa_translate_stat',line) for line in orig):raise ValueError('Archivio originale non trovato')
    link=(artifact/'wiiu-vfs-boundary-statfix.map').read_text()
    if '/staged/libraries/wutdevoptab/devoptab_fsa_utils.o' not in (artifact/'corrected-linked-object.txt').read_text() or re.search(r'libwut\.a\([^)]*devoptab_fsa_utils[^)]*\)',link):raise ValueError('Oggetto WUT corretto non provato')
    headers=(artifact/'abi-source-proof.txt').read_text().splitlines()
    if len(headers)!=3 or any(not x.endswith(': OK') for x in headers):raise ValueError('ABI sorgente non corrispondente')
    if 'wut 1.9.2-1' not in (artifact/'toolchain.txt').read_text().splitlines():raise ValueError('WUT non corrispondente')
    sd=artifact/'sd-fixtures'
    if sd.is_symlink() or not sd.is_dir() or {p.name for p in sd.iterdir()}!=set(FIXTURE):raise ValueError('Fixture SD incoerente')
    if (artifact/'sd-fixtures.sha256').read_text().splitlines()!=[digest+'  '+name for name,(_,digest) in FIXTURE.items()]:raise ValueError('Manifest fixture incoerente')
    for name,(size,digest) in FIXTURE.items():
        check(sd/name,digest)
        if (sd/name).stat().st_size!=size:raise ValueError('Dimensione fixture incoerente')
    return rpx,sd


def estimate_ok(result):
    stats=result['stat_observations'];expected={'sample_stat':20,'sample_fstat':20,'directory_stat':0,'empty_fstat':0,'empty_stat':0,'written_fstat':1}
    if result['directory_fd']:expected['directory_fstat']=0
    return set(stats)==set(expected) and all(stats[k]['blocks']==v and stats[k]['blocks']==stats[k]['size']//512+int(stats[k]['size']%512!=0) for k,v in expected.items())


def self_test():
    strict.self_test()
    rows={'sample_stat':{'size':10061,'blocks':20},'sample_fstat':{'size':10061,'blocks':20},'directory_stat':{'size':0,'blocks':0},'empty_fstat':{'size':0,'blocks':0},'empty_stat':{'size':0,'blocks':0},'written_fstat':{'size':8,'blocks':1}}
    result=dict(stat_observations=rows,directory_fd=False);assert estimate_ok(result)
    for key in list(rows):
        old=rows[key]['blocks'];rows[key]['blocks']=old+1;assert not estimate_ok(result);rows[key]['blocks']=old
        prior=rows.pop(key);assert not estimate_ok(result);rows[key]=prior
    result['directory_fd']=True;assert not estimate_ok(result);rows['directory_fstat']={'size':0,'blocks':0};assert estimate_ok(result)
    print('KODI_WUT_STAT_ESTIMATE_CLASSIFIER_SELF_TEST_PASS')


def run(a):
    launcher=qualified.launcher(a.package);rpx,sd=verify_artifacts(a.artifact.resolve(),a.host.resolve())
    if launcher.LOCAL_FILE_SD_FIXTURE!=FIXTURE:raise ValueError('Fixture provider non corrispondente')
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    proof=dict(source=SOURCE,rpx_sha256=RPX_SHA,launcher_sha256=qualified.LAUNCHER_SHA,provider_run=qualified.RUN,provider_source=qualified.SOURCE,cemu_sha256=qualified.BINARY,manifest_sha256=qualified.MANIFEST,mode=a.mode)
    (output/'input-proof.json').write_text(json.dumps(proof,indent=2));outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,strict.terminal_observed,sd_content=sd)
    log=outcome['log'];result=strict.classify(log);guest_ok=result['ok'];estimate=estimate_ok(result) if guest_ok else False;mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] '+strict.PREFIX in line)
    trap=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x];reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    result.update(proof,logical_estimate_verified=estimate,terminal_observed=strict.terminal_observed(log),mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=guest_ok,kodi_cfile=False,smb=False,physical=False)
    result['ok']=bool(guest_ok and estimate and result['terminal_observed'] and mode_ok and not trap and lifecycle_ok);result['status']='GUEST_WUT_STAT_BOUNDARY_PASS' if result['ok'] else 'GUEST_WUT_STAT_BOUNDARY_FAIL'
    (output/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return result['ok']


def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--host',type=Path);p.add_argument('--output',type=Path);p.add_argument('--mode',choices=('jit','interp'));p.add_argument('--seconds',type=int);a=p.parse_args()
    if a.self_test:self_test();return
    if a.verify_only:
        if not a.artifact or not a.host:p.error('artifact e host richiesti')
        verify_artifacts(a.artifact,a.host);print('KODI_WUT_STAT_GUEST_PIN_PASS');return
    if not all((a.package,a.artifact,a.host,a.output,a.mode,a.seconds)):p.error('pin e directory richiesti')
    raise SystemExit(0 if run(a) else 1)

if __name__=='__main__':main()
