#!/usr/bin/env python3
"""Same immutable stdlib RPX and original strict oracle on newly qualified JIT."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/'cemu-combined-qualified'))
import qualified
strict=qualified.load('strict_original_stdlib',CI/'kodi-python-stdlib-cemu/gate.py','4923a3be1a44014c798c5f86581e2ad38c0b11d52e9415f8187b0252dd95814e')


def run(a):
    rpx=strict.verify_artifacts(a.artifact.resolve(),a.host.resolve());launcher=qualified.launcher(a.package)
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=True)
    proof=dict(source=strict.SOURCE,rpx_sha256=strict.RPX_SHA,frozen_sha256=strict.FROZEN_SHA,launcher_sha256=qualified.LAUNCHER_SHA,provider_run=qualified.RUN,provider_source=qualified.SOURCE,cemu_sha256=qualified.BINARY,manifest_sha256=qualified.MANIFEST,mode='jit')
    (output/'input-proof.json').write_text(json.dumps(proof,indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,'jit',a.seconds,strict.terminal_observed)
    log=outcome['log'];result=strict.classify(log);guest_ok=result['ok'];mode_ok=launcher.mode_verified(log,'jit',lambda line:'[OSConsole] '+strict.PREFIX in line)
    trap=[x for x in log.splitlines() if 'CEMU_PPC_TRAP_TAKEN HLE' in x];reason=outcome['harness_reason'];stopped=outcome['host_stopped_by_harness'];rc=outcome['host_process_rc']
    lifecycle_ok=(reason=='GUEST_TERMINAL' or (reason=='EMULATOR_EXITED' and not stopped)) and rc==0
    result.update(proof,terminal_observed=strict.terminal_observed(log),mode_verified=mode_ok,trap_diagnostics=trap,harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=guest_ok,kodi_api=False,entropy_tested=False,network_tested=False,physical=False)
    result['ok']=bool(guest_ok and result['terminal_observed'] and mode_ok and not trap and lifecycle_ok);result['status']='GUEST_PY_STDLIB_JIT_PASS' if result['ok'] else 'GUEST_PY_STDLIB_JIT_FAIL'
    (output/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return result['ok']


def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--verify-only',action='store_true');p.add_argument('--package',type=Path);p.add_argument('--artifact',type=Path);p.add_argument('--host',type=Path);p.add_argument('--output',type=Path);p.add_argument('--seconds',type=int);a=p.parse_args()
    if a.self_test:strict.self_test();return
    if a.verify_only:
        if not a.artifact or not a.host:p.error('artifact e host richiesti')
        strict.verify_artifacts(a.artifact,a.host);print('KODI_PY_STDLIB_JIT_PIN_PASS');return
    if not all((a.package,a.artifact,a.host,a.output,a.seconds)):p.error('pin e directory richiesti')
    raise SystemExit(0 if run(a) else 1)

if __name__=='__main__':main()
