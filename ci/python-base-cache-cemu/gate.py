#!/usr/bin/env python3
"""Qualify exact original core RPX linked with installed base archive."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

CI=Path(__file__).resolve().parents[1];ROOT=CI.parent
sys.path.insert(0,str(CI/'cemu-combined-qualified'));import qualified
SOURCE='0c351f5aae3c98f7889cc4722b93fbe192a3c636'
MANIFEST='21ea3aa24ae23ac76fb9d5014f333b85b9ecea78202a67e227c920271e96d185'
IDENTITY='9b22ebe414568ebbbd81c4120f58f630ccb0ce0eb246134ad5446c24540fcf5c'
ARCHIVE='af19ed1ce790e46c35acc35d21e31d0fcfeecd7b52861e7ba04d1676874d5cfc'
RPX='6b425091d1118705cf37719dea4f53d313469b9fefc3e4290859b4b9c0b00835'
WUHB='bfe699fd527667f1991c7677e9c47e2e949258816f8821c63b7e0002d594f929'
CORE_PINS={
 'source-commit.txt':'0756f732297c883570c74b024b910551fa3ddc8a994285b0100d7818febf8b14',
 'cross-source-proof.txt':'9588a3500c9afb023410afa78f626329eb13cf2613f30094954f5e6a9be970ec',
 'linked-symbols.txt':'8cb8be29855f6237a804cb8adfc2a85cca182e60a1b2074331edb87a40a07649',
 'format-report.txt':'b62b92e4f57b9b08657b9f986fea86f36223a89b9f3e0ac2c2baed394ad5a9ac',
 'pyconfig.h':'9e935920f70b96717f2322bd684dc8dbe5d328a9459cba6c9182e3a6074dd99e',
 'config.log':'af5697ddb3f03a076c7b3fc2d23ba87fd546b5b5405a615f7b37ef9a8434eaec',
 'target-archive-headers.txt':'20c6496605e0116274ab6a2f32c0f380ff220f9394cb71ed457686facbf9ef6e',
 'target-ssize-abi.log':'4ae46177e44366125b33d74cc5d67ddc6ae3cb181c7c9a7bbdb0c4fd7b042d7c',
 'target-timezone-abi.log':'a87e14ea667ab3105efb4480a12d7c43415e84cbadab9b7beade2ac2da029a8f',
 'frozen-proof.json':'e6ce8bab64ada8179412d87d237bc2edcbb334ebe8f0290a7fdfdf015c2c3b5c',
 'tss-source-proof.txt':'93a5f15c4f8f87b58da70e087996075b05234a2fe8951e110f6451431b876f61',
 'tss-linked-object.txt':'fe6bdea33350801171fc3de2f39862ad38268cae3886dd919ace02a6e8cf8b08',
 'tss-link-proof.txt':'be4bcf3c431a60146698c16101a17780493bc43861cd0a8034cc4c3af5f94327',
 'python-core.map':'05da4393d7ddc3c78581a145e6a500b251a75ffb6abc08696bf84b453d7b4a02',
 'host/host-proof.log':'ef27f0c45f3c34fb471cc803a27401a09d58b0fdb5e7f01719f583d71d47575c',
 'host/frozen-proof.json':'e6ce8bab64ada8179412d87d237bc2edcbb334ebe8f0290a7fdfdf015c2c3b5c',
 'kodi-wiiu-python-core.rpx':RPX,'kodi-wiiu-python-core.wuhb':WUHB,
}
HOOKS='__syscall_tls_create __syscall_tls_set __syscall_tls_get __syscall_tls_delete WiiUTssInit WiiUTssCleanupCurrent WiiUTssShutdown'.split()

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(p,digest):
 if p.is_symlink() or not p.is_file() or sha(p)!=digest:raise ValueError('Pin mismatch '+str(p))
def load(name,path,digest=None):
 if digest:check(path,digest)
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
oracle=load('core_oracle',ROOT/'python-core-gate/verify_log.py','19e3d09da3dd0c7d07ac3130fc75945a903a0591d4b8f8a8ce13f0d0a9b0f5eb')
pack=load('base_package',ROOT/'python-core-cache/package.py')

def verify_install(p):
 check(p/'manifest.json',MANIFEST);check(p/'lib/libpython3.11.a',ARCHIVE)
 m=json.loads((p/'manifest.json').read_text());identity=hashlib.sha256(json.dumps(m['identity'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
 if identity!=IDENTITY or m['producer_commit']!=SOURCE:raise ValueError('Package producer identity mismatch')
 if len(m['files'])!=192 or sum(x['size'] for x in m['files'].values())!=10006009:raise ValueError('Package payload size mismatch')
 pack.verify(p,m['identity'],'/usr/bin/x86_64-linux-gnu',MANIFEST)
 return m

def verify_artifacts(artifact):
 p=artifact/'install';core=artifact/'core';verify_install(p)
 for name,digest in CORE_PINS.items():check(core/name,digest)
 if (core/'source-commit.txt').read_text().splitlines()!=[SOURCE] or sha(p/'include/pyconfig.h')!=sha(core/'pyconfig.h'):raise ValueError('Wrong core or configuration')
 rpx=core/'kodi-wiiu-python-core.rpx';data=rpx.read_bytes()
 if len(data)!=2553388 or data[:6]!=b'\x7fELF\x01\x02' or data[16:20]!=b'\xfe\x01\x00\x14':raise ValueError('Invalid RPX format')
 if (core/'SHA256SUMS').read_text().splitlines()!=[RPX+'  kodi-wiiu-python-core.rpx',WUHB+'  kodi-wiiu-python-core.wuhb']:raise ValueError('RPX manifest mismatch')
 if oracle.verify((core/'host/host-proof.log').read_text().splitlines(),'linux')!=5:raise ValueError('Original host proof mismatch')
 syms=(core/'linked-symbols.txt').read_text().splitlines()
 if any(sum(bool(re.fullmatch(r'[0-9a-fA-F]+\s+T\s+'+re.escape(sym),line)) for line in syms)!=1 for sym in HOOKS):raise ValueError('Native TSS provider missing')
 if pack.EXCLUDED & {line.split()[-1] for line in syms if line.split()}:raise ValueError('Excluded modules present')
 if '/python-tss-gate/source/wiiu_tss.o' not in (core/'tss-linked-object.txt').read_text() or not re.search(r'/python-base-package/core/target/libpython3\.11\.a\(config\.o\)',(core/'python-core.map').read_text()):raise ValueError('Archive provenance missing')
 return rpx

def classify(log):
 rows=[];exits=[]
 for i,line in enumerate(log.splitlines()):
  if '[OSConsole] ' in line:
   v=line.split('[OSConsole] ',1)[1].strip()
   if v.startswith(('KODI_PY_CORE_','KODI_PY_TSS_INTEG_','KODI_PY_ALLOC_DIAG ')):rows.append((i,v))
  m=re.search(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$',line)
  if m:exits.append((i,int(m[1])))
 markers=[v for _,v in rows];ok=False
 if len(markers)==8:
  core=markers[1:5]+markers[7:8]
  before=re.fullmatch(r'KODI_PY_TSS_INTEG_STATE stage=after_python keys=0 records=1 cleanups=(\d+)',markers[5])
  after=re.fullmatch(r'KODI_PY_TSS_INTEG_SHUTDOWN cleanup=1 keys=0 records=0 cleanups=([1-9]\d*) stopped=1',markers[6])
  try:ok=bool(oracle.verify(core,'wiiu')==5 and markers[0]=='KODI_PY_TSS_INTEG_INIT installed=1' and before and after and int(after.group(1))>=int(before.group(1)))
  except ValueError:ok=False
 return dict(ok=bool(ok and len(exits)==1 and exits[0][0]>rows[-1][0] and exits[0][1]==0),markers=markers,actual_exits=[x[1] for x in exits])

def terminal_observed(log):
 g=[];e=[]
 for i,l in enumerate(log.splitlines()):
  m=re.search(r'\[OSConsole\] KODI_PY_CORE_EXIT rc=(\d+)$',l)
  if m:g.append((i,int(m[1])))
  m=re.search(r'The title terminated the process by calling coreinit\.exit\((\d+)\)$',l)
  if m:e.append((i,int(m[1])))
 return len(g)==len(e)==1 and g[0][0]<e[0][0] and g[0][1]==e[0][1]

def selftest():
 rows=['KODI_PY_TSS_INTEG_INIT installed=1','KODI_PY_CORE_INIT version=3.11.7 (main) platform=wiiu isolated=1','KODI_PY_CORE_CALLBACK ordinal=0 utf8_bytes=6 id_bytes=6','KODI_PY_CORE_CALLBACK ordinal=1 utf8_bytes=3 id_bytes=6','KODI_PY_CORE_PASS frozen_import=1 strict_utf8=1 callback=2 negative=2 finalize=0','KODI_PY_TSS_INTEG_STATE stage=after_python keys=0 records=1 cleanups=0','KODI_PY_TSS_INTEG_SHUTDOWN cleanup=1 keys=0 records=0 cleanups=1 stopped=1','KODI_PY_CORE_EXIT rc=0']
 log=lambda rows:'\n'.join('[OSConsole] '+v for v in rows)+'\nThe title terminated the process by calling coreinit.exit(0)'
 assert classify(log(rows))['ok'] and terminal_observed(log(rows))
 for i in range(len(rows)):
  assert not classify(log(rows[:i]+rows[i+1:]))['ok'] and not classify(log(rows[:i]+[rows[i]]+rows[i:]))['ok']
 for a,b in [('keys=0','keys=1'),('records=0','records=1'),('cleanup=1','cleanup=0'),('cleanups=1','cleanups=0'),('stopped=1','stopped=0'),('callback=2','callback=1'),('exit(0)','exit(1)')]:assert not classify(log(rows).replace(a,b))['ok']
 print('KODI_PY_BASE_CACHE_GUEST_CLASSIFIER_PASS')

def run(a):
 launcher=qualified.launcher(a.package);rpx=verify_artifacts(a.artifact);o=a.output;o.mkdir(parents=True,exist_ok=True)
 proof=dict(source=SOURCE,rpx_sha256=RPX,archive_sha256=ARCHIVE,manifest_sha256=MANIFEST,identity=IDENTITY,provider_run=qualified.RUN,cemu_sha256=qualified.BINARY,mode=a.mode)
 (o/'input-proof.json').write_text(json.dumps(proof,indent=2));outcome=launcher.run_guest(a.package,rpx,o,a.mode,a.seconds,terminal_observed)
 log=outcome['log'];result=classify(log);mode_ok=launcher.mode_verified(log,a.mode,lambda line:'[OSConsole] KODI_PY_CORE_' in line)
 traps=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x];reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
 lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
 result.update(proof,terminal_observed=terminal_observed(log),mode_verified=mode_ok,trap_diagnostics=traps,harness_reason=reason,host_process_rc=rc,physical=False,kodi_api=False,entropy_tested=False,network_tested=False)
 result['ok']=bool(result['ok'] and result['terminal_observed'] and mode_ok and not traps and lifecycle_ok);(o/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return result['ok']

def main():
 p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--verify-install-only',action='store_true');p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--output',type=Path);p.add_argument('--mode',choices=('jit','interp'));p.add_argument('--seconds',type=int);a=p.parse_args()
 if a.self_test:selftest();return
 if a.verify_install_only:verify_install(a.artifact);print('KODI_PY_BASE_CACHE_INSTALLED_PIN_PASS');return
 if a.verify_only:verify_artifacts(a.artifact);print('KODI_PY_BASE_CACHE_IMMUTABLE_PIN_PASS');return
 if not run(a):raise SystemExit(1)

if __name__=='__main__':main()
