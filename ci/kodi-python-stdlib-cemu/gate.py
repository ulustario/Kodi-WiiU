#!/usr/bin/env python3
"""Exact CPython offline stdlib guest on the qualified interpreter only."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

CI=Path(__file__).resolve().parents[1]
LAUNCHER=CI/'cemu-verified-runtime/launcher.py'
LAUNCHER_SHA='540e5dda996a198341faae11fa65f4b1f28d3e80c1ed8093d017c0581d3178f0'
SOURCE='109de5782f1edd9fa715f56c90dd722281efe68e'
RPX_NAME='kodi-wiiu-python-stdlib.rpx'
RPX_SHA='0036350feef69db310662379942b4128df87ec3c34628d6dbf973ba5d6010f22'
RPX_BYTES=2749029
WUHB_NAME='kodi-wiiu-python-stdlib.wuhb'
WUHB_SHA='7bb4a89005c423093a542cde8b95b0127f72594bf6bc135c886717f86d173c70'
FROZEN_SHA='25c93e681c753684fd46f9b9e22bab35b883a23f551cbf963fc298752fde549a'
NATIVE_PINS={
    'source-commit.txt':'b661b1a4c65c00d81e6cf059054d2634634d5781bdace01932f97424af0b8920',
    'format-report.txt':'983d478fadb91b32a60be0f1910d93cd32c1c423955dcd811c23f867a1b06b75',
    'frozen-stdlib-identity.txt':'ad37a958b5927099b75a46827f840926feb02108a20ae1f8b283cf7267ec7287',
    'frozen-stdlib-proof.json':'25c93e681c753684fd46f9b9e22bab35b883a23f551cbf963fc298752fde549a',
    'linked-symbols.txt':'64677ec2babaef81991f0650294e10f09c47b37fdd32753428ecd961f3ab4892',
    'tss-linked-object.txt':'16e763ab15914961b838baec5435c2f835e00a5b323c772a31115473c93768b6',
    'python-stdlib.map':'a403c25b116891fe4f3392c888367b69458f5db7ed7c4ec5e0d196306aaee2b4',
    'core-dependency/source-commit.txt':'b661b1a4c65c00d81e6cf059054d2634634d5781bdace01932f97424af0b8920',
    'core-dependency/cross-source-proof.txt':'9588a3500c9afb023410afa78f626329eb13cf2613f30094954f5e6a9be970ec',
    'core-dependency/tss-source-proof.txt':'93a5f15c4f8f87b58da70e087996075b05234a2fe8951e110f6451431b876f61',
    'core-dependency/config.log':'683373fd7f512673211d806636daa7549e22febac631e68b93f2e49c6f35f863',
    'core-dependency/pyconfig.h':'9e935920f70b96717f2322bd684dc8dbe5d328a9459cba6c9182e3a6074dd99e',
    'core-dependency/target-archive-headers.txt':'dfab541efc86f4536dc547b660aec63613d04a9066970f2262a1edc2b747ae5c',
    'core-dependency/target-ssize-abi.log':'4ae46177e44366125b33d74cc5d67ddc6ae3cb181c7c9a7bbdb0c4fd7b042d7c',
    'core-dependency/target-timezone-abi.log':'a87e14ea667ab3105efb4480a12d7c43415e84cbadab9b7beade2ac2da029a8f',
    'core-dependency/archive-sha256.txt':'336b210ac753ee51852b4cc128d346cb85b8f128d64779ed7a8f5bf230a407d8',
    'core-dependency/PYTHON3-VERSION':'59302295d5c59d0e3bcb21b37c674eb1bb4752f330279d0a5f99dc2a619be51b',
    'core-dependency/CPython-LICENSE':'3b2f81fe21d181c499c59a256c8e1968455d6689d269aa85373bfb6af41da3bf',
}
HOST_PINS={
    'host-frozen-stdlib.log':'19f3b38991bd5d405edbfe3f44ae9aca919ed55e9f0cd4d1ac1b94424c213a61',
    'host-frozen-negative.log':'9b9b764d50db62b6921fdf132ac2d64d8f8bc82e90923e1220fd9577c0b7433b',
    'frozen-stdlib-proof.json':'25c93e681c753684fd46f9b9e22bab35b883a23f551cbf963fc298752fde549a',
}
SYMBOLS='__syscall_tls_create __syscall_tls_set __syscall_tls_get __syscall_tls_delete WiiUTssInit WiiUTssSnapshot WiiUTssCleanupCurrent WiiUTssShutdown Py_PreInitialize Py_InitializeFromConfig PyImport_ImportModule PyObject_CallNoArgs Py_FinalizeEx PyInit__thread PyInit_posix PyInit__io PyInit__sre PyInit__collections PyInit__operator PyInit__weakref PyInit_time PyThread_start_new_thread pthread_create pthread_detach sem_init sem_wait sem_post'.split()
EXCLUDED={'PyInit__json','PyInit__ssl','PyInit__socket','PyInit__hashlib','PyInit__ctypes','PyInit__posixsubprocess','PyInit__multiprocessing','PyInit__posixshmem'}
PREFIX='KODI_PY_STDLIB_'
PASS=PREFIX+'PASS json_bytes=74 strict=2 pure_json=1 thread=1 joined=1 ident_distinct=1 finalize=0 kodi_api=0'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def check(path,digest):
    if path.is_symlink() or not path.is_file() or sha(path)!=digest:raise ValueError('Pin non corrispondente: '+path.name)
check(LAUNCHER,LAUNCHER_SHA)


def verify_artifacts(artifact,host):
    for path,digest in {**NATIVE_PINS,RPX_NAME:RPX_SHA,WUHB_NAME:WUHB_SHA}.items():check(artifact/path,digest)
    for path,digest in HOST_PINS.items():check(host/path,digest)
    if (artifact/'source-commit.txt').read_text().splitlines()!=[SOURCE] or (artifact/'core-dependency/source-commit.txt').read_text().splitlines()!=[SOURCE]:raise ValueError('Commit non corrispondente')
    rpx=artifact/RPX_NAME;data=rpx.read_bytes()
    if len(data)!=RPX_BYTES or data[:6]!=b'\x7fELF\x01\x02' or data[16:20]!=b'\xfe\x01\x00\x14':raise ValueError('RPX formato non valido')
    if (artifact/'SHA256SUMS').read_text().splitlines()!=[RPX_SHA+'  '+RPX_NAME,WUHB_SHA+'  '+WUHB_NAME]:raise ValueError('Manifest RPX/WUHB incoerente')
    if sha(artifact/'frozen-stdlib-proof.json')!=FROZEN_SHA or sha(host/'frozen-stdlib-proof.json')!=FROZEN_SHA:raise ValueError('Frozen module manifest non corrispondente')
    frozen=json.loads((artifact/'frozen-stdlib-proof.json').read_text())
    if frozen['version']!='3.11.7' or len(frozen['modules'])!=25 or sum(row['size'] for row in frozen['modules'])!=537207:raise ValueError('Modulo freeze non corrispondente')
    if [m['module'] for m in frozen['modules']][-6:]!=['json','json.decoder','json.encoder','json.scanner','threading','kodi_wiiu_stdlib_probe']:raise ValueError('Ordine moduli non corrispondente')
    # The target uses genuine archive/dependencies and direct TSS definitions.
    raw=(artifact/'linked-symbols.txt').read_text().splitlines()
    if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+'+re.escape(sym),line)) for line in raw)!=1 for sym in SYMBOLS):raise ValueError('Simboli forti reali mancanti')
    if EXCLUDED & {line.split()[-1] for line in raw if line.split()}:raise ValueError('Modulo escluso presente')
    if (artifact/'core-dependency/tss-source-proof.txt').read_text().splitlines()!=['python-tss-gate/source/wiiu_tss.c: OK','python-tss-gate/source/wiiu_tss.h: OK']:raise ValueError('Sorgente TSS non qualificato')
    if '/python-tss-gate/source/wiiu_tss.o' not in (artifact/'tss-linked-object.txt').read_text():raise ValueError('Oggetto TSS non collegato')
    headers=(artifact/'core-dependency/target-archive-headers.txt').read_text();classes=re.findall(r'^\s*Class:\s*(.*?)$',headers,re.M);endian=re.findall(r'^\s*Data:\s*(.*?)$',headers,re.M);machines=re.findall(r'^\s*Machine:\s*(.*?)$',headers,re.M)
    if len(classes)!=145 or any(x!='ELF32' for x in classes) or len(endian)!=145 or any('big endian' not in x for x in endian) or len(machines)!=145 or any(x!='PowerPC' for x in machines):raise ValueError('Archivio nativo non corrispondente')
    cfg=(artifact/'core-dependency/config.log').read_text().splitlines()
    if any(cfg.count('ac_cv_func_'+api+'=no')!=1 for api in ('chroot','fchdir','fdatasync','setgroups')):raise ValueError('Controlli linker reali non corrispondenti')
    h=(host/'host-frozen-stdlib.log').read_text().splitlines()
    if len(h)!=3 or not h[0].startswith(PREFIX+'INIT platform=linux version=3.11.7 ') or h[1:]!=[PASS,PREFIX+'EXIT rc=0']:raise ValueError('Prova host reale mancante')
    neg=(host/'host-frozen-negative.log').read_text()
    if "ModuleNotFoundError: No module named 'json.encoder'" not in neg or PREFIX+'EXIT rc=5' not in neg:raise ValueError('Prova dipendenza negativa mancante')
    return rpx


def classify(log):
    rows=[];exits=[]
    for i,line in enumerate(log.splitlines()):
        if '[OSConsole] ' in line:
            p=line.split('[OSConsole] ',1)[1].strip()
            if p.startswith(PREFIX):rows.append((i,p))
        m=re.search(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$',line)
        if m:exits.append((i,int(m.group(1))))
    markers=[x[1] for x in rows];worker=None;cleanup=None;ok=False
    if len(markers)==6:
        a=re.fullmatch(PREFIX+r'TSS_WORKER keys=([1-9]\d*) records=1 cleanups=([1-9]\d*)',markers[2])
        b=re.fullmatch(PREFIX+r'TSS_SHUTDOWN cleanup=1 keys=0 records=0 cleanups=([1-9]\d*) stopped=1',markers[4])
        if a and b:
            worker=dict(keys=int(a[1]),records=1,cleanups=int(a[2]));cleanup=int(b[1]);ok=(cleanup>=2 and cleanup>worker['cleanups'])
        ok=ok and markers[0]==PREFIX+'TSS installed=1' and markers[1].startswith(PREFIX+'INIT platform=wiiu version=3.11.7 ') and markers[3]==PASS and markers[5]==PREFIX+'EXIT rc=0'
    success=bool(ok and len(exits)==1 and exits[0][0]>rows[-1][0] and exits[0][1]==0)
    return dict(ok=success,markers=markers,worker_tss=worker,final_tss_cleanups=cleanup,actual_exits=[x[1] for x in exits])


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
    rows=[PREFIX+'TSS installed=1',PREFIX+'INIT platform=wiiu version=3.11.7 (main)',PREFIX+'TSS_WORKER keys=1 records=1 cleanups=1',PASS,PREFIX+'TSS_SHUTDOWN cleanup=1 keys=0 records=0 cleanups=2 stopped=1',PREFIX+'EXIT rc=0']
    def log(vals):return '\n'.join('[OSConsole] '+v for v in vals)+'\nThe title terminated the process by calling coreinit.exit(0)'
    positive=log(rows);assert classify(positive)['ok'] and terminal_observed(positive)
    for i in range(len(rows)):
        assert not classify(log(rows[:i]+rows[i+1:]))['ok']
        assert not classify(log(rows[:i]+[rows[i]]+rows[i:]))['ok']
    for bad in (positive.replace('keys=1 records=1','keys=0 records=1'),positive.replace('records=1','records=2'),positive.replace('cleanups=1','cleanups=0'),positive.replace('cleanups=2','cleanups=1'),positive.replace('cleanup=1','cleanup=0'),positive.replace('stopped=1','stopped=0'),positive.replace('json_bytes=74','json_bytes=72'),positive.replace('joined=1','joined=0'),positive.replace('exit(0)','exit(1)'),positive.replace('platform=wiiu','platform=linux'),positive.replace('[OSConsole] ','',1),positive.split('The title terminated')[0],log([rows[0],rows[1],rows[3],rows[2],rows[4],rows[5]])):
        assert not classify(bad)['ok']
    failed=log([rows[0],rows[1],PREFIX+'FAIL step=execute',PREFIX+'EXIT rc=5']).replace('exit(0)','exit(5)')
    assert terminal_observed(failed) and not classify(failed)['ok']
    print('KODI_PY_STDLIB_GUEST_CLASSIFIER_SELF_TEST_PASS')


def run(a):
    sys.path.insert(0,str(LAUNCHER.parent));import launcher
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA or a.mode!='interp':raise ValueError('Provider/interprete non corrispondenti')
    rpx=verify_artifacts(a.artifact.resolve(),a.host.resolve());output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    proof=dict(source=SOURCE,rpx_sha256=RPX_SHA,frozen_sha256=FROZEN_SHA,launcher_sha256=LAUNCHER_SHA,cemu_sha256=a.cemu_sha,manifest_sha256=a.manifest_sha,mode=a.mode)
    (output/'input-proof.json').write_text(json.dumps(proof,indent=2));outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,terminal_observed)
    log=outcome['log'];result=classify(log);guest_ok=result['ok'];mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] '+PREFIX in line)
    trap=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x];reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    result.update(proof,terminal_observed=terminal_observed(log),mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=guest_ok,kodi_api=False,entropy_tested=False,network_tested=False,physical=False)
    result['ok']=bool(guest_ok and result['terminal_observed'] and mode_ok and not trap and lifecycle_ok);result['status']='GUEST_PY_STDLIB_PASS' if result['ok'] else 'GUEST_PY_STDLIB_FAIL'
    (output/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return result['ok']


def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--host',type=Path);p.add_argument('--output',type=Path);p.add_argument('--cemu-sha');p.add_argument('--manifest-sha');p.add_argument('--mode',choices=('interp',));p.add_argument('--seconds',type=int);a=p.parse_args()
    if a.self_test:self_test();return
    if a.verify_only:
        if not a.artifact or not a.host:p.error('artifact e host richiesti')
        verify_artifacts(a.artifact,a.host);print('KODI_PY_STDLIB_GUEST_PIN_PASS');return
    if not all((a.package,a.artifact,a.host,a.output,a.cemu_sha,a.manifest_sha,a.mode,a.seconds)):p.error('pin e directory richiesti')
    raise SystemExit(0 if run(a) else 1)

if __name__=='__main__':main()
