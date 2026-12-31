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

# TitleId dal vero RPX 57bc91f4: CafeSystem.cpp generateHashFromRawRPXData.
TITLE="ffffffff613d9c54"
SOURCE="57bc91f470673514bc5395f953f407e1a77e7c81"
RPX_SHA="f3f0da571292be9f7726e89b7f080a284606746e642585c7bd34d27325797caf"
# Cemu v2.6, a6fb0a48: PPCRecompiler.cpp:489-500 ritorna prima
# dell'inizializzazione se il flag è attivo (ppcRecompilerEnabled=false).
# CafeSystem.cpp:798-838 non carica profili in modalità RPX standalone.
# CPU-Mode stampa ActiveSettings (non il backend realmente utilizzato).
DISABLED="Recompiler disabled. Command line --force-interpreter was passed"
INITIALIZED="Recompiler initialized"

def verify_mode(log):
    lines=[line.split("] ",1)[-1].strip() for line in log.splitlines()]
    disabled=[i for i,line in enumerate(lines) if line==DISABLED]
    guest=[i for i,line in enumerate(lines) if line.startswith("[OSConsole] KODI_GL_CONTEXT ")]
    return len(disabled)==1 and len(guest)==1 and disabled[0]<guest[0] and INITIALIZED not in lines

# Verifica aggiuntiva dei metodi originali e del draw clip indipendente.
CLIP_CPU="KODI_CLIP_ORIGINAL_PASS checks=14 failure=0"
CLIP_GPU="KODI_CLIP_GPU_PASS samples=4"
CLIP_PIXEL=re.compile(r"KODI_CLIP_PIXEL (left_texel|right_texel|outside_left|outside_right) xy=(\d+),(\d+) got=(\d+),(\d+),(\d+),(\d+) expected=(\d+),(\d+),(\d+),(\d+) (PASS|FAIL)")
CLIP_EXPECTED=[
 ("left_texel",12,16,(31,13,7,255)),
 ("right_texel",20,16,(96,160,224,192)),
 ("outside_left",8,16,(26,51,77,102)),
 ("outside_right",26,16,(26,51,77,102)),
]

def verify_clip(log):
    markers=[line.split("[OSConsole] ",1)[1].strip() for line in log.splitlines() if "[OSConsole] " in line]
    clip=[(i,m) for i,m in enumerate(markers) if m.startswith("KODI_CLIP_")]
    if len(clip)!=6 or clip[0][1]!=CLIP_CPU or clip[-1][1]!=CLIP_GPU:return False
    try:
        matrix=markers.index(gl.MATRIX_PASS)
        first=markers.index("KODI_GL_SHADER_PASS mode=0 limited=0")
        gui=markers.index("KODI_GL_GUI_PIXELS_PASS")
        fbo=markers.index("KODI_GL_FBO_RGBA16_PASS")
    except ValueError:return False
    if not matrix<clip[0][0]<first or not gui<clip[1][0]<clip[-1][0]<fbo:return False
    for (_,line),(label,x,y,expected) in zip(clip[1:-1],CLIP_EXPECTED):
        m=CLIP_PIXEL.fullmatch(line)
        if not m:return False
        g=m.groups()
        if (g[0],int(g[1]),int(g[2]))!=(label,x,y) or g[11]!="PASS":return False
        actual=tuple(map(int,g[3:7]))
        claimed=tuple(map(int,g[7:11]))
        if claimed!=expected or any(v>255 for v in actual):return False
        if any(abs(a-b)>3 for a,b in zip(actual,expected)):return False
    return True

def verify_artifact(artifact):
    # Stessi manifest, SHA e controlli del gate GL precedente, ma senza
    # modificarne il pin storico (che attiverebbe un secondo workflow).
    p=artifact/"kodi-wiiu-gl-gate.rpx"
    data=p.read_bytes()
    if len(data)!=3323369 or data[:7]!=b"\x7fELF\x01\x02\x01" or data[16:20]!=b"\xfe\x01\x00\x14":
        raise ValueError("RPX non corrispondente al build fissato")
    if gl.gate.hash_file(p)!=RPX_SHA or (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:
        raise ValueError("SHA RPX diversa dal pin esterno")
    pins=["https://github.com/xbmc/xbmc/tree/"+gl.SHADER_PIN,
          "https://github.com/vbarros22/gx2gl/tree/"+gl.GX2GL_PIN,
          "https://github.com/vbarros22/CafeGLSL/tree/"+gl.CAFE_PIN,
          "https://github.com/ulustario/Kodi-WiiU/tree/"+SOURCE]
    if (artifact/"source-pins.txt").read_text().splitlines()!=pins:
        raise ValueError("Pin sorgenti incoerenti")
    for path,expected in [("original-gui-shaders.sha256",gl.SHADER_SHA),
                          ("original-matrix.sha256",gl.ORIGINAL_MATRIX_SHA),
                          ("staged-matrix.sha256",gl.STAGED_MATRIX_SHA)]:
        if (artifact/path).read_text()!=expected:raise ValueError("Manifest originale/staged incoerente: "+path)
    for path,expected in [
        ("provider-trace.json","c881ffd329fe87fa55a6bf8368b6bc3b64cdb51b8333ef9e7f1ec78fe6190ba5"),
        ("original-graphic-context.sha256","c4c418422afbd2086a537828ec51001d0fd1230bc2c83dd4089a36f287211c42"),
        ("staged-graphic-context.sha256","9c8100e56220f15f03bb90c8fc856a275588d3335c4f69553705c4e440a8da7a")]:
        if gl.gate.hash_file(artifact/path)!=expected:raise ValueError("Manifest GraphicContext/provider incoerente: "+path)
    for path,names in [
      ("linked-matrix-nm.txt",("CMatrixGL::MultMatrixf","CMatrixGL::Project","glMatrixProject","glMatrixModview")),
      ("linked-graphic-context-nm.txt",("CGraphicContext::ClipRect","CGraphicContext::SetClipRegion",
         "CGraphicContext::ScaleFinalCoords","CRecursiveMutex::getRecursiveAttr","pthread_create","pthread_join","pthread_mutex_lock","pthread_mutex_trylock"))]:
        symbols=(artifact/path).read_text()
        if not all(name in symbols for name in names):raise ValueError("Oggetto originale non presente nel link: "+path)
    return p

def clip_self_test():
    sample=[gl.MATRIX_PASS,CLIP_CPU,"KODI_GL_SHADER_PASS mode=0 limited=0","KODI_GL_GUI_PIXELS_PASS"]
    for name,x,y,expected in CLIP_EXPECTED:
        color=",".join(map(str,expected))
        sample.append(f"KODI_CLIP_PIXEL {name} xy={x},{y} got={color} expected={color} PASS")
    sample.extend([CLIP_GPU,"KODI_GL_FBO_RGBA16_PASS"])
    def lines(m):return "\n".join("[00] [OSConsole] "+x for x in m)
    assert verify_clip(lines(sample))
    assert not verify_clip(lines(sample[:-2]+sample[-1:]))
    wrong=list(sample);wrong[4]=wrong[4].replace("got=31,","got=0,")
    assert not verify_clip(lines(wrong))
    duplicate=sample[:5]+[sample[4]]+sample[5:]
    assert not verify_clip(lines(duplicate))
    reordered=sample[:4]+[sample[5],sample[4]]+sample[6:]
    assert not verify_clip(lines(reordered))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for x in ("cemu","artifact","output"):parser.add_argument("--"+x,type=Path)
    parser.add_argument("--source");parser.add_argument("--rpx-sha")
    a=parser.parse_args()
    if a.self_test:
        gl.self_test()
        clip_self_test()
        guest="[00] [OSConsole] KODI_GL_CONTEXT max_texture=8192 version=3.3"
        assert verify_mode("[00] "+DISABLED+"\n[00] CPU-Mode: 3\n"+guest)
        assert not verify_mode("[00] CPU-Mode: 0 (gameprofile)\n"+guest)
        assert not verify_mode("[00] "+DISABLED+"\n[00] "+INITIALIZED+"\n"+guest)
        assert not verify_mode(guest+"\n[00] "+DISABLED)
        assert not verify_mode("[00] "+DISABLED+"\n[00] "+DISABLED+"\n"+guest)
        print("KODI_GL_INTERPRETER_HOST_TEST_PASS (solo classificatore)")
        return
    if not all((a.cemu,a.artifact,a.output,a.source,a.rpx_sha)):parser.error("specificare pin e directory")
    if a.source!=SOURCE or a.rpx_sha!=RPX_SHA:
        raise ValueError("Il controllo richiede esattamente il nuovo RPX GraphicContext")
    cemu=a.cemu.resolve()
    if cemu.stat().st_size!=gl.gate.CEMU_BYTES or gl.gate.hash_file(cemu)!=gl.gate.CEMU_SHA:
        raise ValueError("AppImage non verificata")
    rpx=verify_artifact(a.artifact.resolve())
    a.output.mkdir(parents=True,exist_ok=True)
    icds=list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    if len(icds)!=1:raise RuntimeError("Il confronto richiede lo stesso backend Vulkan llvmpipe")
    with tempfile.TemporaryDirectory(prefix="cemu-kodi-gl-interpreter-") as temp:
        # Stesso launcher, con il solo flag CLI; il profilo standalone non viene caricato.
        wrapper=Path(temp)/"cemu-interpreter"
        wrapper.write_text("#!/bin/sh\nset -eu\n"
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
    clip_ok=verify_clip(log)
    result.update(interpreter_mode_verified=mode_ok,expected_title_verified=title_ok,graphic_context_verified=clip_ok)
    if clip_ok:result.update(graphic_context_checks=14,software_clip_pixel_checks=4)
    passed=result["status"]=="GUEST_CORE_PASS" and mode_ok and title_ok and clip_ok
    outcome={"release":"v2.6","cemu_sha256":gl.gate.CEMU_SHA,"rpx_sha256":RPX_SHA,
             "source":SOURCE,"interpreter_reference_run":52957113538,
             "attempts":[result],"gui_gl_interpreter_pass":passed,
             "physical_display_verified":False}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if passed else 1)

if __name__=="__main__":main()
