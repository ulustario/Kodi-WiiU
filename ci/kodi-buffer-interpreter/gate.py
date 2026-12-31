#!/usr/bin/env python3
"""Confronto controllato JIT/interprete sullo stesso RPX originale Kodi."""
import argparse
import importlib.util
import json
from pathlib import Path
import shlex
import tempfile

spec=importlib.util.spec_from_file_location("strict_buffer",
    Path(__file__).resolve().parents[1]/"kodi-buffer-cemu"/"gate.py")
buffer=importlib.util.module_from_spec(spec)
spec.loader.exec_module(buffer)

# Stesso RPX diagnostico già eseguito con JIT nel run 52957232071.
TITLE="ffffffff3ba0bd5c"
SOURCE="a6375f78c11a889928e554a781214a89f720552e"
RPX_SHA="8a135a8c30173c7eeac298aa0fb41fd4dfb3363c06275a1f235e4bdb2349b986"
# Cemu v2.6 a6fb0a48, PPCRecompiler.cpp:489-500 ritorna prima
# dell'inizializzazione col flag CLI attivo. CPU-Mode in ActiveSettings
# non dimostra l'effettivo backend su RPX standalone.
DISABLED="Recompiler disabled. Command line --force-interpreter was passed"
INITIALIZED="Recompiler initialized"
FIRST="[OSConsole] KODI_BUFFER_TRACE lock_gate_enter"

def verify_mode(log):
    lines=[line.split("] ",1)[-1].strip() for line in log.splitlines()]
    disabled=[i for i,line in enumerate(lines) if line==DISABLED]
    guest=[i for i,line in enumerate(lines) if line==FIRST]
    return len(disabled)==1 and len(guest)==1 and disabled[0]<guest[0] and INITIALIZED not in lines

def self_test():
    buffer.self_test()
    guest="[00] "+FIRST
    assert verify_mode("[00] "+DISABLED+"\n[00] CPU-Mode: 3\n"+guest)
    assert not verify_mode("[00] CPU-Mode: 0 (gameprofile)\n"+guest)
    assert not verify_mode("[00] "+DISABLED+"\n[00] "+INITIALIZED+"\n"+guest)
    assert not verify_mode(guest+"\n[00] "+DISABLED)
    assert not verify_mode("[00] "+DISABLED+"\n[00] "+DISABLED+"\n"+guest)
    print("KODI_BUFFER_INTERPRETER_HOST_TEST_PASS (solo classificatore)")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for x in ("cemu","artifact","output"):parser.add_argument("--"+x,type=Path)
    parser.add_argument("--source");parser.add_argument("--rpx-sha")
    a=parser.parse_args()
    if a.self_test:
        self_test()
        return
    if not all((a.cemu,a.artifact,a.output,a.source,a.rpx_sha)):parser.error("specificare pin e directory")
    if a.source!=SOURCE or a.rpx_sha!=RPX_SHA:raise ValueError("Il confronto richiede esattamente il RPX del run JIT")
    cemu=a.cemu.resolve()
    if cemu.stat().st_size!=buffer.gate.CEMU_BYTES or buffer.gate.hash_file(cemu)!=buffer.gate.CEMU_SHA:
        raise ValueError("AppImage non verificata")
    rpx=buffer.verify_artifact(a.artifact.resolve(),a.source,a.rpx_sha)
    a.output.mkdir(parents=True,exist_ok=True)
    icds=list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    if len(icds)!=1:raise RuntimeError("Il confronto richiede lo stesso backend Vulkan llvmpipe")
    with tempfile.TemporaryDirectory(prefix="cemu-kodi-buffer-interpreter-") as temp:
        wrapper=Path(temp)/"cemu-interpreter"
        wrapper.write_text("#!/bin/sh\nset -eu\n"+"exec "+shlex.quote(str(cemu))+' --force-interpreter "$@"\n')
        wrapper.chmod(0o700)
        # Esatto classificatore originale: 24 marker, CRC, lock/join,
        # id, move, weak lifetime e uscita guest0 non modificati.
        buffer.gate.classify=buffer.classify
        result=buffer.gate.attempt("vulkan",wrapper,rpx,a.output,600,Path(temp),icds[0])
    log=(a.output/"vulkan"/"cemu-log.txt").read_text()
    mode_ok=verify_mode(log)
    title_ok=("Generated placeholder TitleId: "+TITLE) in log
    result.update(interpreter_mode_verified=mode_ok,expected_title_verified=title_ok)
    passed=result["status"]=="GUEST_CORE_PASS" and mode_ok and title_ok
    outcome={"release":"v2.6","cemu_sha256":buffer.gate.CEMU_SHA,"rpx_sha256":RPX_SHA,
             "source":SOURCE,"comparison_jit_run":52957232071,
             "attempts":[result],"kodi_buffer_interpreter_pass":passed,
             "physical_hardware_verified":False}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if passed else 1)

if __name__=="__main__":main()
