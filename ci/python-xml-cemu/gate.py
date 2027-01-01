#!/usr/bin/env python3
"""Qualify exact cached XML RPX; known post-link obsolete symbol oracle only."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/'cemu-combined-qualified'));import qualified
SOURCE='6347b9fa42af8479ef2d27da7476309e35543912'
RPX_NAME='kodi-wiiu-python-xml.rpx'
RPX_SHA='3599598f2143df9d37689fe6378cff5cdecb746ed2fe2c137bd96d1dcdd41b7f'
RPX_BYTES=2955514
WUHB_NAME='kodi-wiiu-python-xml.wuhb'
WUHB_SHA='8831fa215b579677ea931602f9a80343d73ad11ab2c36318893090b83b8a72fb'
FROZEN_SHA='0168b74a5d6ba842cdfccddacf6c01cfaf1a5030e1a827d62293af3145763893'
ARCHIVE='af19ed1ce790e46c35acc35d21e31d0fcfeecd7b52861e7ba04d1676874d5cfc'
MANIFEST='21ea3aa24ae23ac76fb9d5014f333b85b9ecea78202a67e227c920271e96d185'
PINS={
 'source-commit.txt':'00b6899ad9483f33be3999f54c04e334a9903e8c550775afea47ef499af07c91',
 'format-report.txt':'ddec6018c144e1d7114ff033a39c8cb0770d4f0d2d1aed05e2a32be9df4f4002',
 'frozen-xml-proof.json':'0168b74a5d6ba842cdfccddacf6c01cfaf1a5030e1a827d62293af3145763893',
 'frozen-xml-identity.txt':'c85963ddc6a1fe9f81a6c27dd57bd1dfba6595abadaedee28f79ff39e22ef0e2',
 'linked-symbols.txt':'55a0c2bd0267eac6a4db8e843bd4012f0fa3807abad7c7d0e0011cddff71317a',
 'python-xml.map':'d3e69748a5f3bb3b410fd5c9b6c366e44387dbba11a33cf2e199d45ab9275c2f',
 'module-proof.txt':'1487c8e47fab884c237bee4ce3c418c3a757c3a516f2d7970dc5a52d13bf6b8a',
 'registration-proof.txt':'bbc2c0f9e223d3f5daab3b7f3718aea2f04ce629ed01e3c9a59061d23684961e',
 'static-archive-headers.txt':'52475a39bb7a9024c568d6e7c138b592ed5de0c68c75bec3b469296cb6c8858d',
 'static-archive-symbols.txt':'8ec4bf70480791f4ab437fa7e57365b66a743aedab320b1be0e10d1d17342053',
 'expat-archive-headers.txt':'db008f3477525aaf8f4a10aaeebecb0d6b933ed8a49e1b470f2ecb12de012d1f',
 'expat-symbols.txt':'3166bb5c098b3ad4a2236c688529cb45bb94d7ead011d8fd1be273b494d8aee7',
 'expat-members.txt':'607c6325a9ce4bfe3fba19242c9aba1d528fcd1d231ce228ae0f799d9ca86912',
 'base-cache-proof.txt':'bfc3ddd97e2d4a730a8b83c5e515a42c2120b1070447a66c4bc62f1146768489',
 'base-cache-sha256.txt':'36cdb2b887bceca03295f64fe0c8f36160a43d962a3bca97664e6a1c65d7afa1',
 'cache-hit-proof.txt':'42516431707a23da89f365c356bf5d9d99e7cfb60b1db3b2e8d73634030d4557',
 'cache-post-proof.txt':'65671d200f31e98d1b185826f51c1519f16303a7c1185075de3834db58b50456',
 'private-archive-proof.txt':'5b985e85833e634674b1b3e5302415056ae52015067e1f362349414552053d14',
 'timing.txt':'cb55945840425929d0beffd53c53f229ec062e9661b495484cc8ca004fe45e2a',
 'tss-source-proof.txt':'93a5f15c4f8f87b58da70e087996075b05234a2fe8951e110f6451431b876f61',
 'host-xml.log':'0e9d4d02b2995ae58bf451513e718a1fa67da646ef15837e465c6790413c682b',
 'host-xml-negative.log':'8814fc4ba3815770594d6b99d2fdf35a649e6f06db80abe88db48fd47aa37e93',
 'host-module-proof.txt':'1bcddaec89ee3f118541867a53282cfa4a75060b27557b870e9cb599b0e4259d',
 'host-private-archive-proof.txt':'880d331ea57bd2dd8dca86821747c39691cba2f9ff13ab0363914d06717bafb0',
 'core-configure/pyconfig.h':'9e935920f70b96717f2322bd684dc8dbe5d328a9459cba6c9182e3a6074dd99e',
 'core-configure/config.log':'0922807efe8259adbe7a95ff5c9137868e2069ea22daf802b54525044c89274c',
 'core-configure/cross-source-proof.txt':'9588a3500c9afb023410afa78f626329eb13cf2613f30094954f5e6a9be970ec',
 'core-configure/target-ssize-abi.log':'4ae46177e44366125b33d74cc5d67ddc6ae3cb181c7c9a7bbdb0c4fd7b042d7c',
 'core-configure/target-timezone-abi.log':'a87e14ea667ab3105efb4480a12d7c43415e84cbadab9b7beade2ac2da029a8f',
 'build.log':'54697d3c7a1b98d622a11dac85a4d8a1076059651d09332bf5fa40a4eac91afb',
 'static-build.log':'dfccab7d728015f0a41339adf794e22d0a57b5322d8a7f7b7888205e0728eabe',
 'native-link.log':'148d33af915cf287e9d75bcedefb163779a21c1c920b8d92b1b9a01f4f7ff3a6',
}
PREFIX='KODI_PY_XML_'
PASS=PREFIX+'PASS starts=7 ends=7 malformed=4 utf8=12 accel=1 finalize=0 kodi_api=0'
SYMBOLS='PyInit_pyexpat PyInit__elementtree __syscall_tls_create __syscall_tls_set __syscall_tls_get __syscall_tls_delete WiiUTssInit WiiUTssCleanupCurrent WiiUTssShutdown Py_PreInitialize Py_InitializeFromConfig PyImport_ImportModule PyObject_CallNoArgs Py_FinalizeEx PyExpat_XML_ParserCreate_MM PyExpat_XML_SetHashSalt'.split()
EXCLUDED={'PyInit__ssl','PyInit__socket','PyInit__hashlib','PyInit__ctypes','PyInit__posixsubprocess','PyInit__multiprocessing','PyInit__posixshmem'}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def check(path,digest):
 if path.is_symlink() or not path.is_file() or sha(path)!=digest:raise ValueError('Pin mismatch '+path.name)

def verify_artifacts(a):
 for name,digest in {**PINS,RPX_NAME:RPX_SHA,WUHB_NAME:WUHB_SHA}.items():check(a/name,digest)
 if (a/'source-commit.txt').read_text().splitlines()!=[SOURCE]:raise ValueError('Source mismatch')
 d=(a/RPX_NAME).read_bytes()
 if len(d)!=RPX_BYTES or d[:6]!=b'\x7fELF\x01\x02' or d[16:20]!=b'\xfe\x01\x00\x14':raise ValueError('RPX format')
 frozen=json.loads((a/'frozen-xml-proof.json').read_text())
 if frozen['version']!='3.11.7' or len(frozen['modules'])!=29 or sum(x['size'] for x in frozen['modules'])!=628543:raise ValueError('Frozen XML mismatch')
 for name,n in [('static-archive-headers.txt',147),('expat-archive-headers.txt',3)]:
  h=(a/name).read_text();g=lambda k:re.findall(r'^\s*'+k+r':\s*(.*?)$',h,re.M)
  if len(g('Class'))!=n or set(g('Class'))!={'ELF32'} or len(g('Data'))!=n or any('big endian' not in x for x in g('Data')) or len(g('Machine'))!=n or set(g('Machine'))!={'PowerPC'}:raise ValueError('PPC archive mismatch')
 if (a/'expat-members.txt').read_text().splitlines()!=['xmlparse.o','xmlrole.o','xmltok.o']:raise ValueError('Expat members mismatch')
 if [l.strip() for l in (a/'registration-proof.txt').read_text().splitlines()]!=['{"pyexpat", PyInit_pyexpat},','{"_elementtree", PyInit__elementtree},']:raise ValueError('Built-in registration mismatch')
 syms=(a/'linked-symbols.txt').read_text().splitlines()
 if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+[Tt]\s+'+re.escape(sym),line)) for line in syms)!=1 for sym in SYMBOLS) or EXCLUDED&{l.split()[-1] for l in syms if l.split()}:raise ValueError('Final symbols mismatch')
 archive_symbols=(a/'expat-symbols.txt').read_text().splitlines()
 if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+'+re.escape(sym),line)) for line in archive_symbols)!=1 for sym in ('PyExpat_XML_ParserCreate','PyExpat_XML_ParserCreate_MM','PyExpat_XML_SetHashSalt')):raise ValueError('Original Expat static symbols mismatch')
 # This exact failed build completed link; its stale convenience-wrapper
 # check was the sole late oracle defect. Stock bindings both invoke MM.
 if any(l.endswith(' PyExpat_XML_ParserCreate') for l in syms):raise ValueError('Expected dead convenience wrapper unexpectedly retained')
 maptext=(a/'python-xml.map').read_text()
 if '/python-tss-gate/source/wiiu_tss.o' not in maptext or 'Modules/expat/libexpat.a(xmlparse.o)' not in maptext or 'PyExpat_XML_ParserCreate_MM' not in maptext:raise ValueError('Native object provenance missing')
 if (a/'base-cache-proof.txt').read_text().strip()!='KODI_PY_BASE_CACHE_VERIFIED '+MANIFEST+' 145' or (a/'base-cache-sha256.txt').read_text().splitlines()!=['/qualified/lib/libpython3.11.a: OK']*2 or (a/'cache-post-proof.txt').read_text().strip()!='KODI_PY_BASE_CACHE_INSTALLED_PIN_PASS':raise ValueError('Cache provenance mismatch')
 if 'base_members=145 new_members=147 changed_prior=1 added=2 cache_sha256='+ARCHIVE not in (a/'private-archive-proof.txt').read_text() or 'base_archive_recompiled=0' not in (a/'timing.txt').read_text():raise ValueError('Private archive mismatch')
 host=(a/'host-xml.log').read_text().splitlines()
 if len(host)!=3 or not host[0].startswith(PREFIX+'INIT platform=linux version=3.11.7 ') or host[1:]!=[PASS,PREFIX+'EXIT rc=0']:raise ValueError('Host proof mismatch')
 neg=(a/'host-xml-negative.log').read_text()
 if "ModuleNotFoundError: No module named 'pyexpat'" not in neg or PREFIX+'EXIT rc=5' not in neg:raise ValueError('Base negative mismatch')
 if not (a/'build.log').read_text().splitlines()[-1].endswith('KODI_WIIU_GATE0_FORMAT_PASS (build-only)'):raise ValueError('Unexpected incomplete build')
 return a/RPX_NAME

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
    for bad in (positive.replace('accel=1','accel=0'),positive.replace('starts=7','starts=6'),positive.replace('malformed=4','malformed=3'),positive.replace('ends=7','ends=6'),positive.replace('utf8=12','utf8=11'),positive.replace('cleanups=1','cleanups=0'),positive.replace('keys=0','keys=1'),positive.replace('records=0','records=1'),positive.replace('cleanup=1','cleanup=0'),positive.replace('stopped=1','stopped=0'),positive.replace('exit(0)','exit(1)'),positive.replace('platform=wiiu','platform=linux'),positive.replace('[OSConsole] ','',1),positive.split('The title terminated')[0],log([rows[0],rows[1],rows[3],rows[2],rows[4]])):
        assert not classify(bad)['ok']
    failed=log([rows[0],rows[1],PREFIX+'FAIL step=execute',PREFIX+'EXIT rc=5']).replace('exit(0)','exit(5)');assert terminal_observed(failed) and not classify(failed)['ok']
    print('KODI_PY_XML_GUEST_CLASSIFIER_SELF_TEST_PASS')


def run(a):
    launcher=qualified.launcher(a.package);rpx=verify_artifacts(a.artifact.resolve());output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    proof=dict(source=SOURCE,rpx_sha256=RPX_SHA,base_archive_sha256=ARCHIVE,base_manifest_sha256=MANIFEST,known_postlink_oracle_only=True,frozen_sha256=FROZEN_SHA,launcher_sha256=qualified.LAUNCHER_SHA,provider_run=qualified.RUN,provider_source=qualified.SOURCE,cemu_sha256=qualified.BINARY,manifest_sha256=qualified.MANIFEST,mode=a.mode)
    (output/'input-proof.json').write_text(json.dumps(proof,indent=2));outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,terminal_observed)
    log=outcome['log'];result=classify(log);guest_ok=result['ok'];mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] '+PREFIX in line)
    trap=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x];reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    result.update(proof,terminal_observed=terminal_observed(log),mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=guest_ok,kodi_api=False,entropy_tested=False,network_tested=False,physical=False)
    result['ok']=bool(guest_ok and result['terminal_observed'] and mode_ok and not trap and lifecycle_ok);result['status']='GUEST_PY_XML_PASS' if result['ok'] else 'GUEST_PY_XML_FAIL'
    (output/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return result['ok']


def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--output',type=Path);p.add_argument('--mode',choices=('jit','interp'));p.add_argument('--seconds',type=int);a=p.parse_args()
    if a.self_test:self_test();return
    if a.verify_only:
        if not a.artifact:p.error('artifact richiesto')
        verify_artifacts(a.artifact);print('KODI_PY_XML_GUEST_PIN_PASS');return
    if not all((a.package,a.artifact,a.output,a.mode,a.seconds)):p.error('pin e directory richiesti')
    raise SystemExit(0 if run(a) else 1)

if __name__=='__main__':main()
