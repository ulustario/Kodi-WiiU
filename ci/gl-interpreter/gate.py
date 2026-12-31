#!/usr/bin/env python3
"""Distingue emulazione CPU da compilatore guest usando il medesimo RPX."""
import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import tempfile
import time

spec=importlib.util.spec_from_file_location("strict_gl",
    Path(__file__).resolve().parents[1]/"gl-cemu"/"gate.py")
gl=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gl)

# TitleId dal vero RPX 5fbf1e4d: CafeSystem.cpp generateHashFromRawRPXData.
TITLE="ffffffff9859d6dc"
SOURCE="5fbf1e4dfa30724a970521b7e3d58c88bd693f84"
RPX_SHA="7a2c855c64740eaf3cb1685585080b730aa80cc8b9937d5de6829320f3be2ea5"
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
    if len(data)!=3384149 or data[:7]!=b"\x7fELF\x01\x02\x01" or data[16:20]!=b"\xfe\x01\x00\x14":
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
        ("staged-graphic-context.sha256","9c8100e56220f15f03bb90c8fc856a275588d3335c4f69553705c4e440a8da7a"),
        ("original-shader-class.sha256","066b0d64a1db7b92ffc0698bb6d7df922aa0b82e50cb63222d6e6d3eadd98ae6"),
        ("staged-shader-class.sha256","0bf21f6db1a1cd2fbdca6673c44a9423f7748d4a9711e06f67321445f0dfc3db"),
        ("original-real-shader.sha256","9c846561645d54ac2d86df4dbeecaef63f4db1202a78c493475a8d42da3c86b3"),
        ("staged-real-shader.sha256","6a0ec4e53ff51a4fe9780915a44c92a2261958ddd4722caee3978756677d85f1"),
        ("original-texture.sha256","a807498d2f5c15c557b06aabfb129275d1aa7b61f324000c4636b05a6b101a05"),
        ("staged-texture.sha256","cafdcca28607d14877fbeaa9af72ec8cd51c7b768b53b38f30e579bf1f0253f4")]:
        if gl.gate.hash_file(artifact/path)!=expected:raise ValueError("Manifest GraphicContext/provider incoerente: "+path)
    for path,names in [
      ("linked-matrix-nm.txt",("CMatrixGL::MultMatrixf","CMatrixGL::Project","glMatrixProject","glMatrixModview")),
      ("linked-graphic-context-nm.txt",("CGraphicContext::ClipRect","CGraphicContext::SetClipRegion",
         "CGraphicContext::ScaleFinalCoords","CRecursiveMutex::getRecursiveAttr","pthread_create","pthread_join","pthread_mutex_lock","pthread_mutex_trylock")),
      ("linked-shader-class-nm.txt",("CGLSLShaderProgram::CompileAndLink","CGLSLShaderProgram::Enable",
         "CGLSLShaderProgram::Disable","CGLSLShaderProgram::Free","CShader::LoadSource",
         "CShader::AppendSource","CShader::InsertSource","CShader::GetSourceWithLineNumbers",
         "kodi_shader_platform::ReadShaderFile","FSAddClient","FSOpenFile","FSReadFile","FSCloseFile","FSDelClient")),
      ("linked-real-shader-nm.txt",("CGLShader::OnCompiledAndLinked","CGLShader::OnEnabled",
        "CGLShader::Free","CGraphicContext::GetGUIMatrix","kodi_real_shader_platform::GuiMatrix",
        "kodi_real_shader_platform::GetViewPort","kodi_real_shader_probe::Run")),
      ("linked-texture-nm.txt",("CTexture::LoadFromMemory","CTexture::Allocate","CTexture::Update",
        "CGLTexture::LoadToGPU","CGLTexture::BindToUnit","KODI::MEMORY::AlignedMalloc",
        "KODI::MEMORY::AlignedFree","posix_memalign","kodi_texture_platform::DrawQuadOriginalBody",
        "kodi_texture_platform::ReleaseHwTexture","kodi_texture_platform::FlushReleases",
        "GetChannelFromARGB","kodi_texture_probe::Run"))]:
        symbols=(artifact/path).read_text()
        if not all(name in symbols for name in names):raise ValueError("Oggetto originale non presente nel link: "+path)
    # La directory content deve contenere esattamente i nove sorgenti fissati,
    # non una selezione sostitutiva o un caricamento finto.
    verify_content(artifact/"content")
    return p

def verify_content(content):
    expected={Path(path):sha for sha,path in
              (line.split(None,1) for line in gl.SHADER_SHA.splitlines())}
    actual={p.relative_to(content) for p in content.rglob("*") if p.is_file()}
    if actual!=set(expected):raise ValueError("File GLSL mancanti o inattesi")
    for path,sha in expected.items():
        p=content/path
        if p.is_symlink() or gl.gate.hash_file(p)!=sha:
            raise ValueError("Contenuto GLSL non corrispondente al pin: "+str(path))

def prepare_layout(artifact, p, root):
    # Cemu 2.6 PrepareForegroundTitleFromStandaloneRPX monta /vol/content
    # soltanto se l'eseguibile è in code/ e content/ è la directory sorella.
    code=root/"code"
    code.mkdir(parents=True)
    target=code/p.name
    shutil.copyfile(p,target)
    shutil.copytree(artifact/"content",root/"content")
    if gl.gate.hash_file(target)!=RPX_SHA:
        raise ValueError("Copia RPX incoerente")
    verify_content(root/"content")
    return target

# Le lunghezze indipendenti sono ricavate dai nove file GPL verificati
# byte per byte nell'artifact, non dai valori "expected" del guest.
SOURCE_MARKER=re.compile(r"KODI_REFLECT source id=(\d+) type=0x([0-9a-f]+) declared=(\d+) actual=(\d+) expected=(\d+) byte_equal=(\d+)")
FRAGMENT_BYTES=(231,324,326,359,391,298,386)
LIMIT_PREFIX_BYTES=len("#define KODI_LIMITED_RANGE 1\n")

def verify_source_marker(got, expected):
    m=SOURCE_MARKER.fullmatch(got)
    if not m:return False
    shader,typ,declared,actual,guest_expected,equal=m.groups()
    return int(shader)>0 and int(typ,16)==expected[0] and int(declared)==expected[1]+1 and \
        int(actual)==int(guest_expected)==expected[1] and equal=="1"

def verify_shader_class(log):
    markers=[line.split("[OSConsole] ",1)[1].strip()
             for line in log.splitlines() if "[OSConsole] " in line]
    # Filtriamo solo le nuove prove più le ancore temporali indipendenti.
    # Il vecchio oracle continua a controllare tutta la sequenza GL e i pixel.
    keys=("KODI_REFLECT source ","KODI_SHADER_CLASS_","KODI_GL_SHADER_PASS ","KODI_GL_PIXEL ",
          "KODI_GL_MATRIX_ORIGINAL_","KODI_CLIP_ORIGINAL_",
          "KODI_GL_SHADERS_14_PASS","KODI_GL_GUI_PIXELS_PASS",
          "KODI_GL_FBO_RGBA16_PASS","KODI_GL_GATE_COUNTS",
          "KODI_GL_CLEANUP_COMPLETED","KODI_GL_GATE_PASS")
    actual=[m for m in markers if m.startswith(keys)]
    want=[gl.MATRIX_PASS,CLIP_CPU,"KODI_SHADER_CLASS_FILE_PASS",
          "KODI_SHADER_CLASS_INVALID stage=vertex PASS",
          "KODI_SHADER_CLASS_INVALID stage=fragment PASS"]
    for mode in range(7):
        for limited in range(2):
            want.extend([(0x8b31,161 if mode==0 else 362),
                         (0x8b30,FRAGMENT_BYTES[mode]+(LIMIT_PREFIX_BYTES if limited else 0))])
            want.extend([f"KODI_SHADER_CLASS_LINK mode={mode} limited={limited} PASS",
                         f"KODI_GL_SHADER_PASS mode={mode} limited={limited}"])
            want.extend(["<pixel>"]*3)
            if (mode,limited)!=(5,0):
                want.append(f"KODI_SHADER_CLASS_FREE mode={mode} limited={limited} PASS")
    want.extend(["KODI_GL_SHADERS_14_PASS","KODI_GL_GUI_PIXELS_PASS",*(["<pixel>"]*3),
                 "KODI_GL_FBO_RGBA16_PASS",gl.COUNTS,
                 "KODI_SHADER_CLASS_FREE mode=5 limited=0 PASS",
                 "KODI_GL_CLEANUP_COMPLETED",
                 "KODI_SHADER_CLASS_PASS compiled=14 released=14 gl_errors=0",gl.PASS])
    return len(actual)==len(want) and all(
        verify_source_marker(got,expected) if isinstance(expected,tuple) else
        got.startswith("KODI_GL_PIXEL ") if expected=="<pixel>" else got==expected
        for got,expected in zip(actual,want))

def shader_class_self_test():
    sample=[gl.MATRIX_PASS,CLIP_CPU,"KODI_SHADER_CLASS_FILE_PASS",
            "KODI_SHADER_CLASS_INVALID stage=vertex PASS",
            "KODI_SHADER_CLASS_INVALID stage=fragment PASS"]
    for mode in range(7):
        for limited in range(2):
            for typ,n in [(0x8b31,161 if mode==0 else 362),
                          (0x8b30,FRAGMENT_BYTES[mode]+(LIMIT_PREFIX_BYTES if limited else 0))]:
                sample.append(f"KODI_REFLECT source id=1 type=0x{typ:x} declared={n+1} actual={n} expected={n} byte_equal=1")
            sample.extend([f"KODI_SHADER_CLASS_LINK mode={mode} limited={limited} PASS",
                           f"KODI_GL_SHADER_PASS mode={mode} limited={limited}"])
            sample.extend(["KODI_GL_PIXEL sample"]*3)
            if (mode,limited)!=(5,0):
                sample.append(f"KODI_SHADER_CLASS_FREE mode={mode} limited={limited} PASS")
    sample.extend(["KODI_GL_SHADERS_14_PASS","KODI_GL_GUI_PIXELS_PASS",*(["KODI_GL_PIXEL sample"]*3),
                   "KODI_GL_FBO_RGBA16_PASS",gl.COUNTS,
                   "KODI_SHADER_CLASS_FREE mode=5 limited=0 PASS","KODI_GL_CLEANUP_COMPLETED",
                   "KODI_SHADER_CLASS_PASS compiled=14 released=14 gl_errors=0",gl.PASS])
    def lines(markers):return "\n".join("[00] [OSConsole] "+m for m in markers)
    assert verify_shader_class(lines(sample))
    for i,m in enumerate(sample):
        if m.startswith("KODI_SHADER_CLASS_"):
            assert not verify_shader_class(lines(sample[:i]+sample[i+1:]))
            assert not verify_shader_class(lines(sample[:i]+[m.replace("PASS","FAIL")]+sample[i+1:]))
            assert not verify_shader_class(lines(sample[:i]+[m]+sample[i:]))
    wrong=list(sample); i=next(i for i,m in enumerate(wrong) if m.startswith("KODI_REFLECT source "))
    wrong[i]=wrong[i].replace("byte_equal=1","byte_equal=0")
    assert not verify_shader_class(lines(wrong))
    wrong=list(sample); wrong[3],wrong[4]=wrong[4],wrong[3]
    assert not verify_shader_class(lines(wrong))
    wrong=list(sample); wrong[-4],wrong[-3]=wrong[-3],wrong[-4]
    assert not verify_shader_class(lines(wrong))
    assert not verify_shader_class("\n".join(sample))

REAL_FACTORS=re.compile(r"KODI_REAL_SHADER_FACTORS enabled=1 clip=1 x=(-?\d+\.\d+) xoff=(-?\d+\.\d+) y=(-?\d+\.\d+) yoff=(-?\d+\.\d+)")
REAL_SCISSOR="KODI_REAL_SHADER_SCISSOR x=12 y=11 w=12 h=12"
REAL_PIXEL=re.compile(r"KODI_REAL_SHADER_PIXEL xy=(\d+),(\d+) got=(\d+),(\d+),(\d+),(\d+)")
REAL_EXPECTED=[
    (17,15,(96,160,224,192)),(10,15,(26,51,77,102)),
    (25,15,(26,51,77,102)),(17,9,(26,51,77,102)),(17,24,(26,51,77,102))]
REAL_PASS="KODI_REAL_SHADER_PASS rotation_rejected=1 freed=1"

def verify_real_shader(log):
    markers=[line.split("[OSConsole] ",1)[1].strip()
             for line in log.splitlines() if "[OSConsole] " in line]
    real=[(i,m) for i,m in enumerate(markers) if m.startswith("KODI_REAL_SHADER_")]
    if len(real)!=8 or real[1][1]!=REAL_SCISSOR or real[-1][1]!=REAL_PASS:return False
    try:
        if not markers.index(CLIP_GPU)<real[0][0]<real[-1][0]<markers.index("KODI_GL_FBO_RGBA16_PASS"):
            return False
    except ValueError:return False
    factors=REAL_FACTORS.fullmatch(real[0][1])
    if not factors:return False
    for value,expected in zip(map(float,factors.groups()),(12,17.5,15,14.75)):
        if not math.isfinite(value) or abs(value-expected)>0.001:return False
    for (_,line),(x,y,reference) in zip(real[2:-1],REAL_EXPECTED):
        p=REAL_PIXEL.fullmatch(line)
        if not p:return False
        xx,yy,*got=map(int,p.groups())
        if (xx,yy)!=(x,y) or any(v<0 or v>255 for v in got):return False
        if any(abs(a-b)>3 for a,b in zip(got,reference)):return False
    return True

def real_shader_self_test():
    sample=[CLIP_GPU,"KODI_REAL_SHADER_FACTORS enabled=1 clip=1 x=12.000 xoff=17.500 y=15.000 yoff=14.750",REAL_SCISSOR]
    for x,y,got in REAL_EXPECTED:sample.append(f"KODI_REAL_SHADER_PIXEL xy={x},{y} got="+",".join(map(str,got)))
    sample.extend([REAL_PASS,"KODI_GL_FBO_RGBA16_PASS"])
    def lines(markers):return "\n".join("[00] [OSConsole] "+m for m in markers)
    assert verify_real_shader(lines(sample))
    for i in range(len(sample)):assert not verify_real_shader(lines(sample[:i]+sample[i+1:]))
    wrong=list(sample);wrong[1]=wrong[1].replace("x=12.000","x=13.000")
    assert not verify_real_shader(lines(wrong))
    wrong=list(sample);wrong[2]=wrong[2].replace("x=12","x=13")
    assert not verify_real_shader(lines(wrong))
    wrong=list(sample);wrong[3]=wrong[3].replace("96,160,224,192","0,0,0,0")
    assert not verify_real_shader(lines(wrong))
    wrong=list(sample);wrong[4],wrong[5]=wrong[5],wrong[4]
    assert not verify_real_shader(lines(wrong))
    wrong=list(sample);wrong[-2]=wrong[-2].replace("freed=1","freed=0")
    assert not verify_real_shader(lines(wrong))

TEXTURE_CPU="KODI_ORIGINAL_TEXTURE_CPU width=16 height=2 pitch=64 aligned=1 padding=1 source_unchanged=1"
TEXTURE_PIXEL=re.compile(r"KODI_ORIGINAL_TEXTURE_PIXEL xy=(\d+),(\d+) got=(\d+),(\d+),(\d+),(\d+)")
TEXTURE_EXPECTED=[
    (8,8,(31,13,7,255)),(16,8,(96,160,224,255)),(24,8,(220,90,30,255)),
    (8,24,(200,20,90,255)),(16,24,(50,210,110,255)),(24,24,(220,90,30,255)),
    (1,1,(0,255,0,255)),(30,30,(26,51,77,102))]
TEXTURE_PASS="KODI_ORIGINAL_TEXTURE_PASS retained=1 released=1 reused=1 deferred=1 flushed=1 freed=1"

def verify_texture(log):
    markers=[line.split("[OSConsole] ",1)[1].strip()
             for line in log.splitlines() if "[OSConsole] " in line]
    tex=[(i,m) for i,m in enumerate(markers) if m.startswith("KODI_ORIGINAL_TEXTURE_")]
    if len(tex)!=10 or tex[0][1]!=TEXTURE_CPU or tex[-1][1]!=TEXTURE_PASS:return False
    try:
        if not markers.index(REAL_PASS)<tex[0][0]<tex[-1][0]<markers.index("KODI_GL_FBO_RGBA16_PASS"):
            return False
    except ValueError:return False
    for (_,line),(x,y,reference) in zip(tex[1:-1],TEXTURE_EXPECTED):
        p=TEXTURE_PIXEL.fullmatch(line)
        if not p:return False
        xx,yy,*got=map(int,p.groups())
        if (xx,yy)!=(x,y) or any(v<0 or v>255 for v in got):return False
        if any(abs(a-b)>3 for a,b in zip(got,reference)):return False
    return True

def texture_self_test():
    sample=[REAL_PASS,TEXTURE_CPU]
    for x,y,got in TEXTURE_EXPECTED:sample.append(f"KODI_ORIGINAL_TEXTURE_PIXEL xy={x},{y} got="+",".join(map(str,got)))
    sample.extend([TEXTURE_PASS,"KODI_GL_FBO_RGBA16_PASS"])
    def lines(markers):return "\n".join("[00] [OSConsole] "+m for m in markers)
    assert verify_texture(lines(sample))
    for i in range(len(sample)):assert not verify_texture(lines(sample[:i]+sample[i+1:]))
    wrong=list(sample);wrong[1]=wrong[1].replace("pitch=64","pitch=12")
    assert not verify_texture(lines(wrong))
    wrong=list(sample);wrong[2]=wrong[2].replace("31,13,7,255","0,0,0,0")
    assert not verify_texture(lines(wrong))
    wrong=list(sample);wrong[3],wrong[4]=wrong[4],wrong[3]
    assert not verify_texture(lines(wrong))
    wrong=list(sample);wrong[-2]=wrong[-2].replace("flushed=1","flushed=0")
    assert not verify_texture(lines(wrong))
    assert not verify_texture(lines(sample[:4]+[sample[3]]+sample[4:]))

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
        shader_class_self_test()
        real_shader_self_test()
        texture_self_test()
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
        raise ValueError("Il controllo richiede esattamente il nuovo RPX Texture originale")
    cemu=a.cemu.resolve()
    if cemu.stat().st_size!=gl.gate.CEMU_BYTES or gl.gate.hash_file(cemu)!=gl.gate.CEMU_SHA:
        raise ValueError("AppImage non verificata")
    rpx=verify_artifact(a.artifact.resolve())
    a.output.mkdir(parents=True,exist_ok=True)
    icds=list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    if len(icds)!=1:raise RuntimeError("Il confronto richiede lo stesso backend Vulkan llvmpipe")
    with tempfile.TemporaryDirectory(prefix="cemu-kodi-gl-interpreter-") as temp:
        # Stesso launcher, con il solo flag CLI; il profilo standalone non viene caricato.
        rpx=prepare_layout(a.artifact.resolve(),rpx,Path(temp)/"title")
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
    shader_ok=verify_shader_class(log)
    real_ok=verify_real_shader(log)
    texture_ok=verify_texture(log)
    result.update(interpreter_mode_verified=mode_ok,expected_title_verified=title_ok,graphic_context_verified=clip_ok,
                  shader_class_verified=shader_ok,original_gui_shader_verified=real_ok,original_texture_verified=texture_ok)
    if clip_ok:result.update(graphic_context_checks=14,software_clip_pixel_checks=4)
    if shader_ok:result.update(original_shader_compiled=14,original_shader_released=14,original_shader_invalid_checks=2,original_shader_roundtrip_checks=28,
                               shader_file_lifecycle_verified=True)
    if real_ok:result.update(original_gui_shader_hardware_clip_verified=True,
                             original_gui_shader_rotation_rejected=True,original_gui_shader_pixel_checks=5)
    if texture_ok:result.update(original_texture_cpu_layout_verified=True,original_texture_pixel_checks=8,
                                original_texture_deferred_release_verified=True,original_drawquad_body_verified=True,
                                distinct_row_edge_padding_verified=False,compressed_texture_verified=False,
                                mipmap_verified=False,gui_texture_complete_class_verified=False)
    passed=result["status"]=="GUEST_CORE_PASS" and mode_ok and title_ok and clip_ok and shader_ok and real_ok and texture_ok
    outcome={"release":"v2.6","cemu_sha256":gl.gate.CEMU_SHA,"rpx_sha256":RPX_SHA,
             "source":SOURCE,"interpreter_reference_run":52957113538,
             "attempts":[result],"gui_gl_interpreter_pass":passed,
             "physical_display_verified":False}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if passed else 1)

if __name__=="__main__":main()
