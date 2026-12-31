#!/usr/bin/env python3
"""Distingue emulazione CPU da compilatore guest usando il medesimo RPX."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import tempfile
import time

spec=importlib.util.spec_from_file_location("strict_gl",
    Path(__file__).resolve().parents[1]/"gl-cemu"/"gate.py")
gl=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gl)

# TitleId placeholder dell'identico RPX nel run JIT 52956539560.
TITLE="ffffffffef8b8b85"
SOURCE="5ea587e01465ba253f217fba34b9a68cab526155"
RPX_SHA="b782ad9b65ef07512a6ce348990ecc54f644d284dd32955e29a1c3efe1a3359f"
MODE=re.compile(r"CPU-Mode: (?:0|Single-core interpreter) \(gameprofile\)")

def verify_mode(log):
    modes=[line.split("] ",1)[-1].strip() for line in log.splitlines() if "CPU-Mode:" in line]
    return len(modes)==1 and MODE.fullmatch(modes[0]) is not None

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for x in ("cemu","artifact","output"):parser.add_argument("--"+x,type=Path)
    parser.add_argument("--source");parser.add_argument("--rpx-sha")
    a=parser.parse_args()
    if a.self_test:
        gl.self_test()
        assert verify_mode("[00] CPU-Mode: 0 (gameprofile)")
        assert not verify_mode("[00] CPU-Mode: 3")
        assert not verify_mode("[00] CPU-Mode: 0 (gameprofile)\n[00] CPU-Mode: 3")
        print("KODI_GL_INTERPRETER_HOST_TEST_PASS (solo classificatore)")
        return
    if not all((a.cemu,a.artifact,a.output,a.source,a.rpx_sha)):parser.error("specificare pin e directory")
    if a.source!=SOURCE or a.rpx_sha!=RPX_SHA:
        raise ValueError("Il confronto richiede esattamente il RPX del run JIT")
    cemu=a.cemu.resolve()
    if cemu.stat().st_size!=gl.gate.CEMU_BYTES or gl.gate.hash_file(cemu)!=gl.gate.CEMU_SHA:
        raise ValueError("AppImage non verificata")
    rpx=gl.verify_artifact(a.artifact.resolve(),a.source,a.rpx_sha)
    a.output.mkdir(parents=True,exist_ok=True)
    icds=list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    if len(icds)!=1:raise RuntimeError("Il confronto richiede lo stesso backend Vulkan llvmpipe")
    with tempfile.TemporaryDirectory(prefix="cemu-kodi-gl-interpreter-") as temp:
        # Launcher identico al gate originale, con il solo profilo CPU e flag CLI.
        # XDG_CONFIG_HOME appartiene alla sandbox dell'attempt, non al profilo utente.
        wrapper=Path(temp)/"cemu-interpreter"
        wrapper.write_text("#!/bin/sh\nset -eu\n"
            'mkdir -p "$XDG_CONFIG_HOME/Cemu/gameProfiles"\n'
            'printf "[CPU]\\ncpuMode=0\\n" > "$XDG_CONFIG_HOME/Cemu/gameProfiles/'+TITLE+'.ini"\n'
            "exec "+shlex.quote(str(cemu))+' --force-interpreter "$@"\n')
        wrapper.chmod(0o700)
        captured=False
        def observe(log):
            nonlocal captured
            r=gl.classify(log)
            if not captured and "KODI_GL_FBO_RGBA16_PASS" in r["markers"] and not r["terminal"]:
                captured=True
                env={k:os.environ[k] for k in ("PATH","DISPLAY","XAUTHORITY","LANG","LC_ALL") if k in os.environ}
                time.sleep(.35)
                gl.gate.capture(a.output/"vulkan"/"screen-after-fbo.png",env)
            return r
        gl.gate.classify=observe
        result=gl.gate.attempt("vulkan",wrapper,rpx,a.output,900,Path(temp),icds[0])
    log=(a.output/"vulkan"/"cemu-log.txt").read_text()
    mode_ok=verify_mode(log)
    title_ok=("Generated placeholder TitleId: "+TITLE) in log
    result.update(interpreter_mode_verified=mode_ok,expected_title_verified=title_ok)
    passed=result["status"]=="GUEST_CORE_PASS" and mode_ok and title_ok
    outcome={"release":"v2.6","cemu_sha256":gl.gate.CEMU_SHA,"rpx_sha256":RPX_SHA,
             "source":SOURCE,"comparison_jit_run":52956539560,
             "attempts":[result],"gui_gl_interpreter_pass":passed,
             "physical_display_verified":False}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if passed else 1)

if __name__=="__main__":main()
