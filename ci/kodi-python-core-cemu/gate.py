#!/usr/bin/env python3
"""Exact CPython diagnostic RPX from real native build, original raw oracle.
No Kodi module compatibility claim, no entropy or guest network test.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

CI = Path(__file__).resolve().parents[1]
ROOT = CI.parent
LAUNCHER = CI / 'cemu-verified-runtime/launcher.py'
ORACLE = ROOT / 'python-core-gate/verify_log.py'
LAUNCHER_SHA = '540e5dda996a198341faae11fa65f4b1f28d3e80c1ed8093d017c0581d3178f0'
ORACLE_SHA = '19e3d09da3dd0c7d07ac3130fc75945a903a0591d4b8f8a8ce13f0d0a9b0f5eb'
SOURCE = 'daf3df12f8c83e5ba4e1c237aa9415c5d94c8d2e'
RPX_NAME = 'kodi-wiiu-python-core.rpx'
RPX_SHA = 'b97bd57ef3932e1fa6ee4d765c62fa335de57ffcdfa97a405c8af82e365e0e31'
RPX_BYTES = 2550285
WUHB_NAME = 'kodi-wiiu-python-core.wuhb'
WUHB_SHA = '59d49257f6ff45892d34661ca46c9f4f055132bbd51ce4a32d6d5ee04a17c075'
FROZEN_SHA = 'e6ce8bab64ada8179412d87d237bc2edcbb334ebe8f0290a7fdfdf015c2c3b5c'
HOST_LOG_SHA = 'ee3360da57a2d1d388838bf5b94de423921917ff7c94a8ad2615cc6cb6c35a6f'
HOST_STDLIB_SHA = 'd8bcbff40488a80ba1056eb5481ca6c59d950176507e4b0078f52f788cd9c45e'
NATIVE_PINS = {
    'source-commit.txt': '1f8b3ea13fcd08620efd7008004a4160370ddf80391edb05b0e636d930bcf6ec',
    'cross-source-proof.txt': '9588a3500c9afb023410afa78f626329eb13cf2613f30094954f5e6a9be970ec',
    'linked-symbols.txt': '9132dfca63ef54a3be75f65e6029c4822ad736d005bbbb51a49a8fe47d8c3f68',
    'format-report.txt': 'e3a89d127b4300b85b9919fc1d1104bff5d038a09e74e91ed2474cd8505a95a5',
    'pyconfig.h': '9e935920f70b96717f2322bd684dc8dbe5d328a9459cba6c9182e3a6074dd99e',
    'config.log': 'f093ca166ac3b066b6a8f7928a37df1447f67a5c974ee5dc1e1080127706c444',
    'target-archive-headers.txt': 'a6e02f3860b051d026b2b29df36f846442e96da37d1c9ab6e0cb46fa940d90b1',
    'target-ssize-abi.log': '4ae46177e44366125b33d74cc5d67ddc6ae3cb181c7c9a7bbdb0c4fd7b042d7c',
    'target-timezone-abi.log': 'a87e14ea667ab3105efb4480a12d7c43415e84cbadab9b7beade2ac2da029a8f',
    'frozen-proof.json': FROZEN_SHA,
}
COMMON_PINS = {
    'PYTHON3-VERSION': '59302295d5c59d0e3bcb21b37c674eb1bb4752f330279d0a5f99dc2a619be51b',
    'CPython-LICENSE': '3b2f81fe21d181c499c59a256c8e1968455d6689d269aa85373bfb6af41da3bf',
}
REQUIRED = {'Py_PreInitialize', 'Py_InitializeFromConfig', 'PyImport_AppendInittab',
            'PyImport_ImportModule', 'PyObject_CallNoArgs', 'Py_FinalizeEx'}
EXCLUDED = {'PyInit__ssl', 'PyInit__socket', 'PyInit__hashlib', 'PyInit__ctypes',
            'PyInit__posixsubprocess', 'PyInit__multiprocessing', 'PyInit__posixshmem'}
OS_APIS = ('chroot', 'fchdir', 'fdatasync', 'setgroups')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_pin(path, digest):
    if path.is_symlink() or not path.is_file() or sha(path) != digest:
        raise ValueError(f'Pin non corrispondente: {path.name}')


check_pin(LAUNCHER, LAUNCHER_SHA)
check_pin(ORACLE, ORACLE_SHA)
spec = importlib.util.spec_from_file_location('original_cpython_oracle', ORACLE)
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)


def verify_artifacts(artifact, host):
    for path, digest in {**NATIVE_PINS, **COMMON_PINS, RPX_NAME: RPX_SHA, WUHB_NAME: WUHB_SHA}.items():
        check_pin(artifact / path, digest)
    for path, digest in {**COMMON_PINS, 'frozen-proof.json': FROZEN_SHA,
                         'host-proof.log': HOST_LOG_SHA, 'host-stdlib.log': HOST_STDLIB_SHA}.items():
        check_pin(host / path, digest)
    if (artifact / 'source-commit.txt').read_text().splitlines() != [SOURCE]:
        raise ValueError('Commit sorgente non corrispondente')
    rpx = artifact / RPX_NAME
    data = rpx.read_bytes()
    if len(data) != RPX_BYTES or data[:6] != b'\x7fELF\x01\x02' or data[16:20] != b'\xfe\x01\x00\x14':
        raise ValueError('RPX formato/dimensione non corrispondente')
    if (artifact / 'SHA256SUMS').read_text().splitlines() != [RPX_SHA+'  '+RPX_NAME, WUHB_SHA+'  '+WUHB_NAME]:
        raise ValueError('Manifest RPX/WUHB incoerente')
    if oracle.verify((host / 'host-proof.log').read_text().splitlines(), 'linux') != 5:
        raise ValueError('Prova host originale mancante')
    if (host / 'host-stdlib.log').read_text().splitlines() != [
        'KODI_PY_STDLIB_HOST_SQLITE_PASS 3.45.1',
        'KODI_PY_STDLIB_HOST_PASS json=1 xml=1 zip=1 zlib=1 struct=1 filesystem=1 thread=1 sample_syntax=1 kodi_api=0']:
        raise ValueError('Prova host stdlib non corrispondente')
    headers = (artifact / 'target-archive-headers.txt').read_text()
    classes = re.findall(r'^\s*Class:\s*(.*?)$', headers, re.M)
    endian = re.findall(r'^\s*Data:\s*(.*?)$', headers, re.M)
    machines = re.findall(r'^\s*Machine:\s*(.*?)$', headers, re.M)
    if not (len(classes)==len(endian)==len(machines)==145 and all(x=='ELF32' for x in classes)
            and all('big endian' in x for x in endian) and all(x=='PowerPC' for x in machines)):
        raise ValueError('Archivio nativo non corrispondente')
    symbols = {x.split()[-1] for x in (artifact / 'linked-symbols.txt').read_text().splitlines() if x.split()}
    if not REQUIRED <= symbols or EXCLUDED & symbols:
        raise ValueError('Simboli interprete/modules non corrispondenti')
    cfg = (artifact / 'config.log').read_text().splitlines()
    if any(cfg.count('ac_cv_func_'+api+'=no') != 1 for api in OS_APIS):
        raise ValueError('Controlli linker POSIX non corrispondenti')
    if (artifact / 'target-ssize-abi.log').read_text().strip() != 'KODI_PY_CORE_SSIZE_ABI_PASS signed=1 bytes=4 max=2147483647 min=-2147483648':
        raise ValueError('ABI ssize_t non corrispondente')
    if (artifact / 'target-timezone-abi.log').read_text().strip() != 'KODI_PY_CORE_TIMEZONE_ABI_LINK_PASS platform=newlib timezone=_timezone daylight=_daylight tzname=posix':
        raise ValueError('ABI timezone non corrispondente')
    return rpx


def classify_guest(log):
    raw=[]; terminal=[]; exits=[]
    for i,line in enumerate(log.splitlines()):
        if 'The title terminated the process by calling coreinit.exit(' in line:
            exits.append((i,line))
        if '[OSConsole] ' not in line:
            continue
        payload=line.split('[OSConsole] ',1)[1].strip()
        if not payload.startswith('KODI_PY_CORE_'):
            continue
        raw.append(payload)
        if payload=='KODI_PY_CORE_EXIT rc=0':
            terminal.append(i)
    try:
        ok=oracle.verify(raw,'wiiu')==5 and len(raw)==5
    except ValueError:
        ok=False
    ok=ok and len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith('coreinit.exit(0)')
    return dict(ok=bool(ok),markers=raw,guest_exit=[x[1] for x in exits])


def self_test():
    oracle.selftest()
    expected=['KODI_PY_CORE_INIT version=3.11.7 (main) platform=wiiu isolated=1',
              'KODI_PY_CORE_CALLBACK ordinal=0 utf8_bytes=6 id_bytes=6',
              'KODI_PY_CORE_CALLBACK ordinal=1 utf8_bytes=3 id_bytes=6',
              'KODI_PY_CORE_PASS frozen_import=1 strict_utf8=1 callback=2 negative=2 finalize=0',
              'KODI_PY_CORE_EXIT rc=0']
    def log(rows):
        return '\n'.join('[OSConsole] '+x for x in rows)+'\nThe title terminated the process by calling coreinit.exit(0)'
    assert classify_guest(log(expected))['ok']
    for i in range(len(expected)):
        assert not classify_guest(log(expected[:i]+expected[i+1:]))['ok']
        assert not classify_guest(log(expected[:i]+[expected[i]]+expected[i:]))['ok']
    for bad in (log(expected).replace('exit(0)','exit(1)'),log(expected).split('The title terminated')[0],
                log(expected).replace('platform=wiiu','platform=linux'),log(expected).replace('[OSConsole] ','',1),
                log([expected[0],expected[2],expected[1],*expected[3:]]),log(expected+['KODI_PY_CORE_FAIL execute'])):
        assert not classify_guest(bad)['ok']
    print('KODI_PY_CORE_CEMU_CLASSIFIER_SELF_TEST_PASS')


def run(a):
    sys.path.insert(0,str(LAUNCHER.parent))
    import launcher
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError('Pin provider Cemu non corrispondente')
    rpx=verify_artifacts(a.artifact.resolve(),a.host.resolve())
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    proof=dict(source=SOURCE,rpx_sha256=RPX_SHA,host_log_sha256=HOST_LOG_SHA,
               frozen_sha256=FROZEN_SHA,oracle_sha256=ORACLE_SHA,launcher_sha256=LAUNCHER_SHA,
               cemu_sha256=a.cemu_sha,manifest_sha256=a.manifest_sha,mode=a.mode)
    (output/'input-proof.json').write_text(json.dumps(proof,indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,lambda log: classify_guest(log)['ok'])
    log=outcome['log'];result=classify_guest(log)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] KODI_PY_CORE_INIT' in line)
    trap=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x]
    reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
    result.update(proof, mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,
                  host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=result['ok'],
                  kodi_api=False,entropy_tested=False,network_tested=False)
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    result['ok']=bool(result['guest_exit_verified'] and mode_ok and not trap and lifecycle_ok)
    result['status']='GUEST_PY_CORE_PASS' if result['ok'] else 'GUEST_PY_CORE_FAIL'
    (output/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    return result['ok']


def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true')
    p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--host',type=Path)
    p.add_argument('--cemu-sha');p.add_argument('--manifest-sha');p.add_argument('--mode',choices=('jit','interp'));p.add_argument('--output',type=Path);p.add_argument('--seconds',type=int)
    a=p.parse_args()
    if a.self_test:self_test();return
    if a.verify_only:
        if not a.artifact or not a.host:p.error('artifact e host richiesti')
        verify_artifacts(a.artifact,a.host);print('KODI_PY_CORE_PIN_PASS');return
    if not all((a.package,a.artifact,a.host,a.cemu_sha,a.manifest_sha,a.mode,a.output,a.seconds)):p.error('pin e directory richiesti')
    raise SystemExit(0 if run(a) else 1)


if __name__=='__main__':main()
