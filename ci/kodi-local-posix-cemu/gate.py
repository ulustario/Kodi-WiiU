#!/usr/bin/env python3
"""Actual original local Kodi factory and POSIX file on qualified Cemu, isolated SD."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

CI=Path(__file__).resolve().parents[1]
PREFIX='KODI_LOCAL_POSIX_'
MARKERS=[
 'MOUNT actual=1',
 'EMPTY size=0 blocks=0 fstat=1 stat=1',
 'WRITTEN size=64 blocks=1 fstat=1 stat=1 bounds=4 cursor=11 actual_byte=1 truncate_unsupported=1',
 'IO factory=original_local posix=original io=64 eof=1 rename=1 delete=1 negatives=9 direct_reject=1',
 'CLEANUP files=0 dirs=0',
 'UNMOUNT actual=1',
 'PASS rc=0 logging_destroyed=1',
]
EXIT=re.compile(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$')
FINAL=re.compile(PREFIX+r'(?:PASS|FAIL) rc=(\d+) logging_destroyed=([01])')
# Native run53153678324 artifact18406084790 ZIP verified independently.
NATIVE={
    'FMT-VERSION':'c13d17455f388c5ea953d4879b20c4af126a30d052ddd2b4ceb7f38818c50aa2',
    'Kodi-GPL-2.0-or-later':'8c0e6fe8979268b2509827f052ef1a87d5e203a8ddc12abd7362abac0820cddd',
    'Kodi-LICENSE.md':'9d2396ef3e091d3b82bc84143e070700412984e8589513570f54e0675d1e8851',
    'SHA256SUMS':'972b5231fcfe1c5517dfd4f43f58f28c9ff7990ed49e8e59218ea44cfdffc079',
    'SPDLOG-VERSION':'d5d70b91afc38647f25ce3923f729e890dc48d2513606215922bf271854dfcf3',
    'abi-source-proof.txt':'a6e0289b3dea80858fab267497a0196cfb4877eaa5f6d34d2c78ea800a571c44',
    'build.log':'9a3f795dfba24eb94fa90702f430363f33d7e362c406fce5533c52f1fd4d19e1',
    'clog-source-proof.txt':'5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a',
    'corrected-linked-object.txt':'91c953155c4ee4ccf20b9e32e04e14ad21d8fa230b64fb01eb3787822b434e2b',
    'fmt-LICENSE.rst':'825c9324e70f8c839c8ba910543dd4a7daee243b86ef960594c11381a19980b8',
    'header-inputs.txt':'cd29ee714d5fc620188dd517cbe0b822da399af60f91721c81fb08413f50aa75',
    'installed.sha256':'f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48',
    'kodi-local-posix.map':'623e117f4ea7b2cf20d8fd04adf0ec315277dcc998a4f03ff81ccd8bfd241b3c',
    'linked-symbols.txt':'ee5f2ceec0b6fdec38af231f8f596f6d73d71865c7b0271a2e66c4b468d981fd',
    'log-deps-identity.txt':'7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7',
    'native-link.log':'ad998492d07fe531b24e3a0e2623bfa5a7f7d38e5038127309fd3d408e8ce237',
    'pcre-configure.log':'ddd899d4aad0696a6f6bc778becc7c170a2f7fdac1952b9c2cde413439deeb8d',
    'sd-fixtures.sha256':'5bd6d455d8ac8819b0fd24eb39c79a7f1623833596d4aaa494bf7b1b0dc4c822',
    'source-commit.txt':'5375bfcb7073bfdfec0d1f2d0e7685db52ed2d9c5ea0462124fac3378537b857',
    'source-proof.txt':'2ab36f3f184019cd663d27823c35b630fea65e150fb52855dba26fcab9ffea43',
    'spdlog-LICENSE':'a7241a379cb98d37788f82c2fc2e484c3ae85dae881fd3406f0637644850926f',
    'spdlog-patch-proof.txt':'d235ed2290867be2cb0b26e8c574b4251f406a0592855aca6986f5ca215d7ab2',
    'target-archive-headers.txt':'baf68aae2479c0da35183adb2c660938fbf5bf9353111233a956b70db639be98',
    'target-elf.txt':'88cf04d64b45e468fda48e31b6c886e5a590d5f6aaa91ece309f8e3834af2010',
    'toolchain.txt':'87b5765acf36395fca480b9381af1aca5713a493bd0232cab6c1a060165f0089',
    'wut-original-archive-symbols.txt':'8f71512201e8567b03e8a89be5b613ccafeefb59437f43dc1beaa9d119b7935e',
    'wut-proof/WUT-LICENSE.txt':'61b4a8df7082243224f15eb3d7f799aa0c71d774de6d7db879a43cef4e579d64',
    'wut-proof/source-proof.txt':'3a3012d91aa9f95943a7234d6f2f799e791d6f056bf91c3e34609bf06898a5be',
    'wut-proof/stat-corrected-assignment.txt':'d5be14f0aa3d0e48984ac0a77c9c81cdf91a2b889011baa3ff0503fb358f273b',
    'wut-proof/stat-original-assignment.txt':'d56ece8d47880a2d940072ad40291bb7c1c56df842564adf179f2a01066832ef',
    'wut-proof/wut-stat.patch':'7e54751c3194f083934059cf6dd72c09e01d99664f744d9c01b63fdea0004929',
}
SOURCE='c86bcdc1790894e4328351210ab73d4645d18e71'
RPX_NAME='kodi-wiiu-local-posix.rpx'
RPX_SHA='ed4cf3b19e07450727bbca3957ee26218a25a375b74c5c26035d69f78ba36a9f'
RPX_SIZE=620797
SYMBOLS='__wut_fsa_translate_stat __wut_fsa_translate_stat_mode __wut_fsa_translate_error WHBMountSdCard WHBUnmountSdCard stat fstat lseek open close read write fsync rename unlink mkdir rmdir'.split()

def rows(log):
    markers=[];exits=[]
    for i,line in enumerate(log.splitlines()):
        if '[OSConsole] ' in line:
            row=line.split('[OSConsole] ',1)[1].strip()
            if row.startswith(PREFIX):markers.append((i,row))
        m=EXIT.search(line)
        if m:exits.append((i,int(m[1])))
    return markers,exits

def terminal_observed(log):
    markers,exits=rows(log)
    return bool(markers and FINAL.fullmatch(markers[-1][1]) and exits and exits[-1][0]>markers[-1][0])

def classify(log):
    markers,exits=rows(log)
    ok=([row for _,row in markers]==[PREFIX+x for x in MARKERS] and
        len(exits)==1 and exits[0][1]==0 and exits[0][0]>markers[-1][0])
    return dict(ok=bool(ok),markers=[row for _,row in markers],actual_exits=[v for _,v in exits])

def self_test():
    def log(lines,exit=0):return '\n'.join('[OSConsole] '+PREFIX+m for m in lines)+f'\nThe title terminated the process by calling coreinit.exit({exit})'
    good=log(MARKERS);assert classify(good)['ok'] and terminal_observed(good)
    invalid=[good.replace('blocks=0','blocks=1',1),good.replace('actual_byte=1','actual_byte=0'),
       good.replace('cursor=11','cursor=12'),good.replace('UNMOUNT actual=1','UNMOUNT actual=0'),
       good.replace('logging_destroyed=1','logging_destroyed=0'),log(MARKERS,1),
       good.split('The title terminated')[0],log(MARKERS+[MARKERS[-1]]),
       good.replace('negatives=9','negatives=8')]
    invalid.extend(log(MARKERS[:i]+MARKERS[i+1:]) for i in range(len(MARKERS)))
    for value in invalid:assert not classify(value)['ok']
    failure=log([MARKERS[0],'FAIL stage=write errno=2','UNMOUNT actual=1','FAIL rc=1 logging_destroyed=1'],1)
    assert terminal_observed(failure) and not classify(failure)['ok']
    print('KODI_LOCAL_POSIX_CLASSIFIER_SELF_TEST_PASS negatives='+str(len(invalid)+1))

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify_native(artifact,fixture):
    if not NATIVE or not SOURCE or not RPX_SHA or not RPX_SIZE:raise ValueError('Missing actual native pins')
    for name,digest in {**NATIVE,RPX_NAME:RPX_SHA}.items():
        p=artifact/name
        if p.is_symlink() or not p.is_file() or sha(p)!=digest:raise ValueError('Native pin mismatch: '+name)
    if (artifact/'source-commit.txt').read_text().splitlines()!=[SOURCE]:raise ValueError('Native source mismatch')
    rpx=artifact/RPX_NAME;d=rpx.read_bytes()
    if len(d)!=RPX_SIZE or d[:6]!=b'\x7fELF\x01\x02' or d[16:20]!=b'\xfe\x01\x00\x14':raise ValueError('Wrong RPX format')
    if (artifact/'SHA256SUMS').read_text().splitlines()!=[RPX_SHA+'  '+RPX_NAME]:raise ValueError('Native manifest mismatch')
    proof=(artifact/'wut-proof/source-proof.txt').read_text().splitlines()
    if proof[0]!='source=0e216c360a305f2fa9ff7eca948132204bfc13ae' or proof.count('patched_unit_sha256=ec83d65fa804ce8853bf3935268aefbc7b4295a4271d34b1edce4cf993acc0f8')!=1:raise ValueError('Wrong actual WUT source')
    linked=(artifact/'linked-symbols.txt').read_text().splitlines()
    if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+'+re.escape(sym),line)) for line in linked)!=1 for sym in SYMBOLS):raise ValueError('Missing genuine native symbols')
    for sym in ('CFileFactory::CreateLoader(CURL const&)','CPosixFile::Open(CURL const&)','CPosixFile::Read(','CPosixFile::Rename(','CURL::SetFileName(','CServiceBroker::CreateLogging()','CServiceBroker::DestroyLogging()'):
        if not any(sym in line for line in linked):raise ValueError('Missing genuine Kodi symbol: '+sym)
    if any(re.search(r'CServiceBroker::(GetNetwork|GetVFSAddonCache|GetSettingsComponent)|CWakeOnAccess::|CPasswordManager::|CFile::(Copy|Delete|Stat)|CURL::Parse\(',line) for line in linked):raise ValueError('Unapproved full/remote service closure')
    link=(artifact/'kodi-local-posix.map').read_text()
    if not re.search(r'/wut-staged/libraries/wutdevoptab/devoptab_fsa_utils(?:\.cpp)?\.o', (artifact/'corrected-linked-object.txt').read_text()) or re.search(r'libwut\.a\([^)]*devoptab_fsa_utils[^)]*\)',link):raise ValueError('Incorrect linked WUT object')
    if 'wut 1.9.2-1' not in (artifact/'toolchain.txt').read_text().splitlines():raise ValueError('Wrong WUT installed package')
    sd=artifact/'sd-fixtures'
    if sd.is_symlink() or not sd.is_dir() or {p.name for p in sd.iterdir()}!=set(fixture):raise ValueError('Wrong isolated SD content')
    for name,(size,digest) in fixture.items():
        p=sd/name
        if p.is_symlink() or not p.is_file() or p.stat().st_size!=size or sha(p)!=digest:raise ValueError('Wrong synthetic SD member')
    if (artifact/'sd-fixtures.sha256').read_text().splitlines()!=[digest+'  '+name for name,(_,digest) in fixture.items()]:raise ValueError('Wrong SD manifest')
    return rpx,sd

def run(a):
    sys.path.insert(0,str(CI/'cemu-combined-qualified'));import qualified
    launcher=qualified.launcher(a.package)
    rpx,sd=verify_native(a.artifact.resolve(),launcher.LOCAL_FILE_SD_FIXTURE)
    if a.verify_only:print('KODI_LOCAL_POSIX_GUEST_PIN_PASS');return True
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    proof=dict(source=SOURCE,rpx_sha256=RPX_SHA,launcher_sha256=qualified.LAUNCHER_SHA,provider_run=qualified.RUN,provider_source=qualified.SOURCE,cemu_sha256=qualified.BINARY,manifest_sha256=qualified.MANIFEST,mode=a.mode)
    (output/'input-proof.json').write_text(json.dumps(proof,indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,terminal_observed,sd_content=sd)
    log=outcome['log'];result=classify(log);guest_ok=result['ok']
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] '+PREFIX in line)
    trap=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x]
    reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    result.update(proof,terminal_observed=terminal_observed(log),mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=guest_ok,kodi_cfile=False,smb=False,physical=False)
    result['ok']=bool(guest_ok and result['terminal_observed'] and mode_ok and not trap and lifecycle_ok);result['status']='GUEST_KODI_LOCAL_POSIX_PASS' if result['ok'] else 'GUEST_KODI_LOCAL_POSIX_FAIL'
    (output/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return result['ok']

def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true')
    p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--output',type=Path)
    p.add_argument('--mode',choices=('jit','interp'));p.add_argument('--seconds',type=int);a=p.parse_args()
    if a.self_test:self_test();return
    if not a.package or not a.artifact or (not a.verify_only and not all((a.output,a.mode,a.seconds))):p.error('Missing exact pin and run arguments')
    raise SystemExit(0 if run(a) else 1)
if __name__=='__main__':main()
