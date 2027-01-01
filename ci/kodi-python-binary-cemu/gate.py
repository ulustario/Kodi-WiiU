#!/usr/bin/env python3
"""Exact CPython built-in _struct/_json guest on qualified combined provider."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/'cemu-combined-qualified'));import qualified
SOURCE='1801c0d95f388cd4d711ffa923fb0c50673ad08e'
RPX_NAME='kodi-wiiu-python-binary.rpx'
RPX_SHA='adb1c54ccc87ce8beb7004f71d23da5648ecdc79cccabdf84e74bada0c840d09'
RPX_BYTES=2761391
WUHB_NAME='kodi-wiiu-python-binary.wuhb'
WUHB_SHA='af0224f1e045504c2150a42efd97415f1ab627fda1abca9172565b0c715d8a69'
FROZEN_SHA='e9f7d7edeb0fd33ee0f107b72c37b102544a87727cd324cbe0513ff53d66f1eb'
NATIVE_PINS={
    'source-commit.txt':'4d4ed9d888aa61c7b0378426e697807c78124fc49f7892b661ee446a83c007c0',
    'format-report.txt':'50f6f9b1045b16a8e64c801ef1b0f8a0b3fca034587bdfd1bad7efbbbe4a04d0',
    'frozen-binary-identity.txt':'6f2476dc3668915d0a8464a5f8e261edf8f11d5b7414286f7844c941e2f44a37',
    'frozen-binary-proof.json':'e9f7d7edeb0fd33ee0f107b72c37b102544a87727cd324cbe0513ff53d66f1eb',
    'linked-symbols.txt':'ae43684ceca72f8f1bec953850bb3d551bad12bb0be7c5dea4ff14e50b259a64',
    'tss-linked-object.txt':'1af7ad73e430f64f791302f4309b6aa5d21d4553a748ea02a973cb421e651ae1',
    'python-binary.map':'050609b16fd64efa565e88760c0eebefcfbf3640aec201c90536bb4bff94dde2',
    'module-proof.txt':'e2d770b0cda3fcde81e9c39c393edd457f535abada9f49633e9a9071b176d6d0',
    'registration-proof.txt':'287b41a2b55fe0bf3ff685e0df6284b56a3b2e42fbe81af4cc409ef7b04deb84',
    'static-archive-headers.txt':'4cf567ab8b8503d67e3eeeb9635eb7ed923eab0fe8ae2a3276342e3ceb382b1b',
    'static-archive-symbols.txt':'b80a779312c4524d2bc7456c29d807b60c6ffed2e8052206db8dc4c2119886c7',
    'base-archive-sha256.txt':'51bc9a49f7592db4687b2cb484f83fe0e76281b71d3b92fce5cd4b9fbc3782a9',
    'static-archive-sha256.txt':'eb08621993b9f2ba887e7ea2fd13d9ccea816789c197d3c0fe3c27047d4febdf',
    'core-dependency/source-commit.txt':'4d4ed9d888aa61c7b0378426e697807c78124fc49f7892b661ee446a83c007c0',
    'core-dependency/cross-source-proof.txt':'9588a3500c9afb023410afa78f626329eb13cf2613f30094954f5e6a9be970ec',
    'core-dependency/tss-source-proof.txt':'93a5f15c4f8f87b58da70e087996075b05234a2fe8951e110f6451431b876f61',
    'core-dependency/config.log':'1962a7d6eea4cd50ca73316122b11d9ff4383b840f176ca762cf857663177f22',
    'core-dependency/pyconfig.h':'9e935920f70b96717f2322bd684dc8dbe5d328a9459cba6c9182e3a6074dd99e',
    'core-dependency/target-archive-headers.txt':'5e3fcd5bac641709bffab9dabce86028d5340e4905b0ca1a49baa033fd77fc65',
    'core-dependency/target-ssize-abi.log':'4ae46177e44366125b33d74cc5d67ddc6ae3cb181c7c9a7bbdb0c4fd7b042d7c',
    'core-dependency/target-timezone-abi.log':'a87e14ea667ab3105efb4480a12d7c43415e84cbadab9b7beade2ac2da029a8f',
    'core-dependency/PYTHON3-VERSION':'59302295d5c59d0e3bcb21b37c674eb1bb4752f330279d0a5f99dc2a619be51b',
    'core-dependency/CPython-LICENSE':'3b2f81fe21d181c499c59a256c8e1968455d6689d269aa85373bfb6af41da3bf',
}
HOST_PINS={
    'host-binary.log':'3e0e571501d43d2f4d0adf768ebd5543496d12a1f37f85ecfcccc224e5b3198a',
    'host-binary-negative.log':'6a006db06051abcbc52f5277af7f510396513bf89a8c05548d99989050748784',
    'frozen-binary-proof.json':'e9f7d7edeb0fd33ee0f107b72c37b102544a87727cd324cbe0513ff53d66f1eb',
    'module-proof.txt':'2d7d465e165c575aff2fc41942a761694ea817e5985832bfdcd3112b033cad1e',
    'registration-proof.txt':'287b41a2b55fe0bf3ff685e0df6284b56a3b2e42fbe81af4cc409ef7b04deb84',
    'static-archive-symbols.txt':'49b946c7bdd2a19da9fc4bbd46ad2390820504683f248d8fcb92a16560ce2f36',
    'base-archive-sha256.txt':'feba1024e0edf98f7d62a9da1fbf2fe336316f2ac050fd2e92b2db07e26c554a',
    'static-archive-sha256.txt':'5cbbb2dc56cdd06523194c28a999fdacd82e8cdf1ef5764e92b8b132dda0fae1',
}
SYMBOLS='PyInit__struct PyInit__json __syscall_tls_create __syscall_tls_set __syscall_tls_get __syscall_tls_delete WiiUTssInit WiiUTssCleanupCurrent WiiUTssShutdown Py_PreInitialize Py_InitializeFromConfig PyImport_ImportModule PyObject_CallNoArgs Py_FinalizeEx'.split()
EXCLUDED={'PyInit__ssl','PyInit__socket','PyInit__hashlib','PyInit__ctypes','PyInit__posixsubprocess','PyInit__multiprocessing','PyInit__posixshmem'}
PREFIX='KODI_PY_BINARY_'
PASS=PREFIX+'PASS struct_be=7 struct_le=7 struct_negative=3 json_bytes=74 json_negative=2 accel=1 pointer=4 big=1 finalize=0 kodi_api=0'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def check(path,digest):
    if path.is_symlink() or not path.is_file() or sha(path)!=digest:raise ValueError('Pin non corrispondente: '+path.name)


def verify_artifacts(artifact,host):
    for path,digest in {**NATIVE_PINS,RPX_NAME:RPX_SHA,WUHB_NAME:WUHB_SHA}.items():check(artifact/path,digest)
    for path,digest in HOST_PINS.items():check(host/path,digest)
    if any((artifact/path).read_text().splitlines()!=[SOURCE] for path in ('source-commit.txt','core-dependency/source-commit.txt')):raise ValueError('Commit non corrispondente')
    rpx=artifact/RPX_NAME;d=rpx.read_bytes()
    if len(d)!=RPX_BYTES or d[:6]!=b'\x7fELF\x01\x02' or d[16:20]!=b'\xfe\x01\x00\x14':raise ValueError('RPX formato non valido')
    if (artifact/'SHA256SUMS').read_text().splitlines()!=[RPX_SHA+'  '+RPX_NAME,WUHB_SHA+'  '+WUHB_NAME]:raise ValueError('Manifest RPX/WUHB incoerente')
    if sha(artifact/'frozen-binary-proof.json')!=FROZEN_SHA or sha(host/'frozen-binary-proof.json')!=FROZEN_SHA:raise ValueError('Frozen module manifest non corrispondente')
    frozen=json.loads((artifact/'frozen-binary-proof.json').read_text())
    if frozen['version']!='3.11.7' or len(frozen['modules'])!=24 or sum(x['size'] for x in frozen['modules'])!=455258 or [m['module'] for m in frozen['modules']][-6:]!=['json','json.decoder','json.encoder','json.scanner','struct','kodi_wiiu_binary_probe']:raise ValueError('Moduli frozen non corrispondenti')
    for base in (artifact,host):
        rows=(base/'registration-proof.txt').read_text().splitlines()
        if [x.strip() for x in rows]!=['{"_struct", PyInit__struct},','{"_json", PyInit__json},']:raise ValueError('Registrazioni built-in non corrispondenti')
        module=(base/'module-proof.txt').read_text().splitlines()
        if 'py_cv_module__struct=yes' not in module or 'py_cv_module__json=yes' not in module or 'static_setup_sha256=aa75cc57031811da550116f301ef730ec433188a2478e33c240a7169505fc6ec' not in module:raise ValueError('Setup statico non corrispondente')
        if (base/'base-archive-sha256.txt').read_text().split()[0]==(base/'static-archive-sha256.txt').read_text().split()[0]:raise ValueError('Archivio non modificato')
        archive=(base/'static-archive-symbols.txt').read_text().splitlines()
        if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+'+re.escape(sym),line)) for line in archive)!=1 for sym in ('PyInit__struct','PyInit__json')):raise ValueError('Simboli statici mancanti')
    raw=(artifact/'linked-symbols.txt').read_text().splitlines()
    if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+'+re.escape(sym),line)) for line in raw)!=1 for sym in SYMBOLS):raise ValueError('Simboli forti reali mancanti')
    if EXCLUDED & {line.split()[-1] for line in raw if line.split()}:raise ValueError('Modulo escluso presente')
    if (artifact/'core-dependency/tss-source-proof.txt').read_text().splitlines()!=['python-tss-gate/source/wiiu_tss.c: OK','python-tss-gate/source/wiiu_tss.h: OK'] or '/python-tss-gate/source/wiiu_tss.o' not in (artifact/'tss-linked-object.txt').read_text():raise ValueError('Provider TSS non qualificato')
    for name,count in (('core-dependency/target-archive-headers.txt',145),('static-archive-headers.txt',147)):
        h=(artifact/name).read_text();classes=re.findall(r'^\s*Class:\s*(.*?)$',h,re.M);endian=re.findall(r'^\s*Data:\s*(.*?)$',h,re.M);machines=re.findall(r'^\s*Machine:\s*(.*?)$',h,re.M)
        if len(classes)!=count or any(x!='ELF32' for x in classes) or len(endian)!=count or any('big endian' not in x for x in endian) or len(machines)!=count or any(x!='PowerPC' for x in machines):raise ValueError('Archivio PPC non corrispondente')
    h=(host/'host-binary.log').read_text().splitlines()
    if len(h)!=3 or not h[0].startswith(PREFIX+'INIT platform=linux version=3.11.7 ') or h[1:]!=[PASS.replace('pointer=4 big=1','pointer=8 big=0'),PREFIX+'EXIT rc=0']:raise ValueError('Prova host reale mancante')
    neg=(host/'host-binary-negative.log').read_text()
    if "ModuleNotFoundError: No module named '_struct'" not in neg or PREFIX+'EXIT rc=5' not in neg:raise ValueError('Prova archivio base negativa mancante')
    return rpx


def classify(log):
    rows=[];exits=[]
    for i,line in enumerate(log.splitlines()):
        if '[OSConsole] ' in line:
            p=line.split('[OSConsole] ',1)[1].strip()
            if p.startswith(PREFIX):rows.append((i,p))
        m=re.search(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$',line)
        if m:exits.append((i,int(m[1])))
    markers=[x[1] for x in rows];cleanup=None;ok=False
    if len(markers)==5:
        m=re.fullmatch(PREFIX+r'TSS_SHUTDOWN cleanup=1 keys=0 records=0 cleanups=([1-9]\d*) stopped=1',markers[3]);cleanup=int(m[1]) if m else None
        ok=cleanup is not None and markers[0]==PREFIX+'TSS installed=1' and markers[1].startswith(PREFIX+'INIT platform=wiiu version=3.11.7 ') and markers[2]==PASS and markers[4]==PREFIX+'EXIT rc=0'
    success=bool(ok and len(exits)==1 and exits[0][0]>rows[-1][0] and exits[0][1]==0)
    return dict(ok=success,markers=markers,final_tss_cleanups=cleanup,actual_exits=[x[1] for x in exits])


def terminal_observed(log):
    guest=[];actual=[]
    for i,line in enumerate(log.splitlines()):
        if '[OSConsole] ' in line:
            m=re.fullmatch(PREFIX+r'EXIT rc=(\d+)',line.split('[OSConsole] ',1)[1].strip())
            if m:guest.append((i,int(m[1])))
        m=re.search(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$',line)
        if m:actual.append((i,int(m[1])))
    return len(guest)==len(actual)==1 and guest[0][0]<actual[0][0] and guest[0][1]==actual[0][1]


def self_test():
    rows=[PREFIX+'TSS installed=1',PREFIX+'INIT platform=wiiu version=3.11.7 (main)',PASS,PREFIX+'TSS_SHUTDOWN cleanup=1 keys=0 records=0 cleanups=1 stopped=1',PREFIX+'EXIT rc=0']
    def log(vals):return '\n'.join('[OSConsole] '+v for v in vals)+'\nThe title terminated the process by calling coreinit.exit(0)'
    positive=log(rows);assert classify(positive)['ok'] and terminal_observed(positive)
    for i in range(len(rows)):
        assert not classify(log(rows[:i]+rows[i+1:]))['ok']
        assert not classify(log(rows[:i]+[rows[i]]+rows[i:]))['ok']
    for bad in (positive.replace('accel=1','accel=0'),positive.replace('struct_be=7','struct_be=6'),positive.replace('struct_negative=3','struct_negative=2'),positive.replace('json_negative=2','json_negative=1'),positive.replace('pointer=4 big=1','pointer=8 big=0'),positive.replace('cleanups=1','cleanups=0'),positive.replace('keys=0','keys=1'),positive.replace('records=0','records=1'),positive.replace('cleanup=1','cleanup=0'),positive.replace('stopped=1','stopped=0'),positive.replace('exit(0)','exit(1)'),positive.replace('platform=wiiu','platform=linux'),positive.replace('[OSConsole] ','',1),positive.split('The title terminated')[0],log([rows[0],rows[1],rows[3],rows[2],rows[4]])):
        assert not classify(bad)['ok']
    failed=log([rows[0],rows[1],PREFIX+'FAIL step=execute',PREFIX+'EXIT rc=5']).replace('exit(0)','exit(5)');assert terminal_observed(failed) and not classify(failed)['ok']
    print('KODI_PY_BINARY_GUEST_CLASSIFIER_SELF_TEST_PASS')


def run(a):
    launcher=qualified.launcher(a.package);rpx=verify_artifacts(a.artifact.resolve(),a.host.resolve());output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    proof=dict(source=SOURCE,rpx_sha256=RPX_SHA,frozen_sha256=FROZEN_SHA,launcher_sha256=qualified.LAUNCHER_SHA,provider_run=qualified.RUN,provider_source=qualified.SOURCE,cemu_sha256=qualified.BINARY,manifest_sha256=qualified.MANIFEST,mode=a.mode)
    (output/'input-proof.json').write_text(json.dumps(proof,indent=2));outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,terminal_observed)
    log=outcome['log'];result=classify(log);guest_ok=result['ok'];mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] '+PREFIX in line)
    trap=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x];reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    result.update(proof,terminal_observed=terminal_observed(log),mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=guest_ok,kodi_api=False,entropy_tested=False,network_tested=False,physical=False)
    result['ok']=bool(guest_ok and result['terminal_observed'] and mode_ok and not trap and lifecycle_ok);result['status']='GUEST_PY_BINARY_PASS' if result['ok'] else 'GUEST_PY_BINARY_FAIL'
    (output/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return result['ok']


def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--host',type=Path);p.add_argument('--output',type=Path);p.add_argument('--mode',choices=('jit','interp'));p.add_argument('--seconds',type=int);a=p.parse_args()
    if a.self_test:self_test();return
    if a.verify_only:
        if not a.artifact or not a.host:p.error('artifact e host richiesti')
        verify_artifacts(a.artifact,a.host);print('KODI_PY_BINARY_GUEST_PIN_PASS');return
    if not all((a.package,a.artifact,a.host,a.output,a.mode,a.seconds)):p.error('pin e directory richiesti')
    raise SystemExit(0 if run(a) else 1)

if __name__=='__main__':main()
