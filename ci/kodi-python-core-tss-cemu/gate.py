#!/usr/bin/env python3
"""Exact CPython with standalone-qualified native TSS provider and original oracle.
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
SOURCE = '1a5bc8b2c876e147f0985dc10711133cb7cf18d2'
RPX_NAME = 'kodi-wiiu-python-core.rpx'
RPX_SHA = '09ffbc313e493b13ca89b557c7e54cce3fbc4e5c5caf90429a8d843b745af60b'
RPX_BYTES = 2553750
WUHB_NAME = 'kodi-wiiu-python-core.wuhb'
WUHB_SHA = '4889b408112b9da1764a856ed0823b75503b89f24de162bfdfd124e9545c2801'
FROZEN_SHA = 'e6ce8bab64ada8179412d87d237bc2edcbb334ebe8f0290a7fdfdf015c2c3b5c'
HOST_LOG_SHA = '6816588b913506cde602480911651cc003040ceb246f46bcc0b993abcd4bcc6d'
HOST_STDLIB_SHA = 'd8bcbff40488a80ba1056eb5481ca6c59d950176507e4b0078f52f788cd9c45e'
HOST_ALLOC_NEGATIVE_SHA = '0b7bc44516404e07201875b26baec5d8b63b6ca0e6de87a9647d9867bea4a132'
NATIVE_PINS = {
    'source-commit.txt': 'e271867b71b8360651ddad6b5716e74247984bd56141d748fc66153172cfa015',
    'cross-source-proof.txt': '9588a3500c9afb023410afa78f626329eb13cf2613f30094954f5e6a9be970ec',
    'linked-symbols.txt': 'c8d2bfc6fa8a153483857d109f859923dbc05e50e17b946c6398f11cda3f4824',
    'format-report.txt': '22fe55aec41ae357677b4141140e08e444c8feac5babd52fb57412f91c0a54ee',
    'pyconfig.h': '9e935920f70b96717f2322bd684dc8dbe5d328a9459cba6c9182e3a6074dd99e',
    'config.log': '8e0cad1c0aed12047e64ce0bdf122fb5ef547b424b8587f23382503bf5a41775',
    'target-archive-headers.txt': 'a6e02f3860b051d026b2b29df36f846442e96da37d1c9ab6e0cb46fa940d90b1',
    'target-ssize-abi.log': '4ae46177e44366125b33d74cc5d67ddc6ae3cb181c7c9a7bbdb0c4fd7b042d7c',
    'target-timezone-abi.log': 'a87e14ea667ab3105efb4480a12d7c43415e84cbadab9b7beade2ac2da029a8f',
    'frozen-proof.json': 'e6ce8bab64ada8179412d87d237bc2edcbb334ebe8f0290a7fdfdf015c2c3b5c',
    'tss-source-proof.txt': '93a5f15c4f8f87b58da70e087996075b05234a2fe8951e110f6451431b876f61',
    'tss-linked-object.txt': '6efaf04493d2701f42276fba61e99930660a4bf712d29dae3caa8a6cb84590d2',
    'tss-link-proof.txt': 'be4bcf3c431a60146698c16101a17780493bc43861cd0a8034cc4c3af5f94327',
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
TSS_HOOKS = ('__syscall_tls_create', '__syscall_tls_set', '__syscall_tls_get', '__syscall_tls_delete',
             'WiiUTssInit', 'WiiUTssCleanupCurrent', 'WiiUTssShutdown')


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
                         'host-proof.log': HOST_LOG_SHA, 'host-stdlib.log': HOST_STDLIB_SHA, 'host-alloc-failure.log': HOST_ALLOC_NEGATIVE_SHA}.items():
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
    host_trace=trace_evidence('\n'.join('[OSConsole] '+v for v in (host / 'host-proof.log').read_text().splitlines()))
    if not host_trace['trace_complete'] or any(r['failures'] for r in host_trace['allocators']):
        raise ValueError('Prova host allocator non corrispondente')
    if 'domain=raw malloc=1 calloc=0 realloc=0 free=0 failures=1 first_kind=1 first_n=1 first_size=134217728' not in (host / 'host-alloc-failure.log').read_text():
        raise ValueError('Prova host limite memoria reale non corrispondente')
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
    defined = (artifact / 'linked-symbols.txt').read_text().splitlines()
    if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+'+re.escape(sym), line)) for line in defined)!=1 for sym in TSS_HOOKS):
        raise ValueError('Definizioni TSS forti mancanti')
    if (artifact/'tss-source-proof.txt').read_text().splitlines() != [
          'python-tss-gate/source/wiiu_tss.c: OK', 'python-tss-gate/source/wiiu_tss.h: OK']:
        raise ValueError('Sorgente TSS non qualificato')
    if (artifact/'tss-link-proof.txt').read_text().strip() != 'KODI_PY_CORE_TSS_STRONG_LINK_PASS provider=standalone-qualified hooks=4':
        raise ValueError('Prova link TSS mancante')
    if '/python-tss-gate/source/wiiu_tss.o' not in (artifact/'tss-linked-object.txt').read_text():
        raise ValueError('Oggetto TSS non collegato')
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


def terminal_observed(log):
    """Stop only after actual guest and Cemu agree on the terminal return code.
    A nonzero exit is evidence of failure, never an accepted success.
    """
    guest=[]; actual=[]
    for i,line in enumerate(log.splitlines()):
        if '[OSConsole] ' in line:
            payload=line.split('[OSConsole] ',1)[1].strip()
            m=re.fullmatch(r'KODI_PY_CORE_EXIT rc=(\d+)',payload)
            if m:guest.append((i,int(m.group(1))))
        m=re.search(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$',line)
        if m:actual.append((i,int(m.group(1))))
    return len(guest)==len(actual)==1 and actual[0][0]>guest[0][0] and actual[0][1]==guest[0][1]


def trace_evidence(log):
    raw=[];status=[];installed=[];counts=[]
    fields=('malloc','calloc','realloc','free','failures','first_kind','first_n','first_size')
    pattern=re.compile(r'KODI_PY_ALLOC_DIAG step=(before_initialize|after_initialize) domain=(raw|mem|obj) '+
                       ' '.join(x+r'=(\d+)' for x in fields))
    for line in log.splitlines():
        if '[OSConsole] ' not in line:continue
        payload=line.split('[OSConsole] ',1)[1].strip()
        if payload.startswith('KODI_PY_ALLOC_STATUS '):
            status.append(payload)
        if not payload.startswith('KODI_PY_ALLOC_DIAG '):continue
        raw.append(payload)
        if payload=='KODI_PY_ALLOC_DIAG installed=3 delegates=original':
            installed.append(payload);continue
        match=pattern.fullmatch(payload)
        if not match:continue
        row=dict(step=match.group(1),domain=match.group(2))
        row.update(zip(fields,map(int,match.groups()[2:])))
        counts.append(row)
    expected=[(step,d) for step in ('before_initialize','after_initialize') for d in ('raw','mem','obj')]
    ok=len(installed)==1 and len(raw)==7 and raw[0]==installed[0] and [(r['step'],r['domain']) for r in counts]==expected
    if ok:
        for b,a in zip(counts[:3],counts[3:]):
            for k in fields[:5]:
                ok=ok and a[k]>=b[k]
            for row in (b,a):
                ok=ok and row['failures']<=row['malloc']+row['calloc']+row['realloc']
                if row['failures']==0:
                    ok=ok and all(row[x]==0 for x in fields[5:])
                else:
                    ok=ok and row['first_kind'] in (1,2,3)
    if len(status)>1:ok=False
    return dict(trace_complete=bool(ok),allocators=counts,py_status=status)


def tss_evidence(log):
    # The original result is independently verified by classify_guest; here
    # additionally enforce real provider setup and cleanup in exact chronology.
    rows=[]; diagnostic=[]; core=[]
    for i,line in enumerate(log.splitlines()):
        if '[OSConsole] ' not in line:continue
        payload=line.split('[OSConsole] ',1)[1].strip()
        if payload.startswith('KODI_PY_TSS_INTEG_'):rows.append((i,payload))
        if payload.startswith('KODI_PY_ALLOC_DIAG '):diagnostic.append(i)
        if payload.startswith('KODI_PY_CORE_'):core.append((i,payload))
    result=dict(tss_complete=False,tss_markers=[x[1] for x in rows])
    if len(rows)!=3 or len(core)!=5 or len(diagnostic)!=7:return result
    first,state,shutdown=rows
    before=re.fullmatch(r'KODI_PY_TSS_INTEG_STATE stage=after_python keys=(\d+) records=(\d+) cleanups=(\d+)',state[1])
    after=re.fullmatch(r'KODI_PY_TSS_INTEG_SHUTDOWN cleanup=1 keys=0 records=0 cleanups=(\d+) stopped=1',shutdown[1])
    if first[1]!='KODI_PY_TSS_INTEG_INIT installed=1' or not before or not after:return result
    count=int(after.group(1));before_count=int(before.group(3))
    result.update(tss_before=dict(keys=int(before.group(1)),records=int(before.group(2)),cleanups=before_count),tss_cleanups=count)
    result['tss_complete']=bool(first[0]<diagnostic[0]<=diagnostic[-1]<core[0][0]<core[3][0]<state[0]<shutdown[0]<core[4][0]
                                and core[3][1].startswith('KODI_PY_CORE_PASS ') and core[4][1]=='KODI_PY_CORE_EXIT rc=0'
                                and count>=1 and count>=before_count)
    return result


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
    assert terminal_observed(log(expected))
    fail=log(['KODI_PY_CORE_FAIL step=initialize error=memory allocation failed','KODI_PY_CORE_EXIT rc=4']).replace('exit(0)','exit(4)')
    assert terminal_observed(fail) and not classify_guest(fail)['ok']
    assert not terminal_observed(fail.replace('exit(4)','exit(0)'))
    assert not terminal_observed(fail.split('The title terminated')[0])
    assert not terminal_observed(fail+'\nThe title terminated the process by calling coreinit.exit(4)')
    diag=['KODI_PY_ALLOC_DIAG installed=3 delegates=original']
    for step in ('before_initialize','after_initialize'):
        for domain in ('raw','mem','obj'):
            diag.append(f'KODI_PY_ALLOC_DIAG step={step} domain={domain} malloc=1 calloc=0 realloc=0 free=0 failures=0 first_kind=0 first_n=0 first_size=0')
    assert trace_evidence(log(diag+expected))['trace_complete']
    assert not trace_evidence(log(diag[:-1]+expected))['trace_complete']
    assert not trace_evidence(log(diag+[diag[1]]+expected))['trace_complete']
    tss=['KODI_PY_TSS_INTEG_INIT installed=1',
         'KODI_PY_TSS_INTEG_STATE stage=after_python keys=0 records=1 cleanups=0',
         'KODI_PY_TSS_INTEG_SHUTDOWN cleanup=1 keys=0 records=0 cleanups=1 stopped=1']
    full=[tss[0],*diag,*expected[:-1],tss[1],tss[2],expected[-1]]
    assert tss_evidence(log(full))['tss_complete']
    for marker in tss:
        index=full.index(marker)
        assert not tss_evidence(log(full[:index]+full[index+1:]))['tss_complete']
        assert not tss_evidence(log(full[:index]+[marker]+full[index:]))['tss_complete']
    for marker in ('cleanup=0','keys=1','records=1','cleanups=0','stopped=0'):
        label=marker.split('=')[0]+'='
        altered=re.sub(label+r'\d+',marker,tss[2],count=1)
        assert not tss_evidence(log([v if v!=tss[2] else altered for v in full]))['tss_complete']
    assert not tss_evidence(log([*full[1:],full[0]]))['tss_complete']
    assert not tss_evidence(log([*full[:-2],full[-1],full[-2]]))['tss_complete']
    print('KODI_PY_TSS_CEMU_CLASSIFIER_SELF_TEST_PASS')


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
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,terminal_observed)
    log=outcome['log'];result=classify_guest(log)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] KODI_PY_TSS_INTEG_INIT ' in line or '[OSConsole] KODI_PY_ALLOC_DIAG installed=' in line or '[OSConsole] KODI_PY_CORE_' in line)
    trap=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x]
    reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
    result.update(trace_evidence(log));result.update(tss_evidence(log))
    result.update(proof, terminal_observed=terminal_observed(log), mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,
                  host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=result['ok'],
                  kodi_api=False,entropy_tested=False,network_tested=False)
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    result['ok']=bool(result['guest_exit_verified'] and result['trace_complete'] and result['tss_complete'] and not any(r['failures'] for r in result['allocators']) and result['terminal_observed'] and mode_ok and not trap and lifecycle_ok)
    result['status']='GUEST_PY_TSS_CORE_PASS' if result['ok'] else 'GUEST_PY_TSS_CORE_FAIL'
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
