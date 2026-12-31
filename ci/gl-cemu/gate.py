#!/usr/bin/env python3
"""Gate reale shader/gui Kodi in Cemu: oracle esterno e uscita guest vera."""
import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import tempfile
import time

spec=importlib.util.spec_from_file_location("gate0_launcher",
    Path(__file__).resolve().parents[1]/"cemu"/"gate.py")
gate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

EXIT="The title terminated the process by calling coreinit.exit(0)"
PASS="KODI_GL_GATE_PASS rc=0 (physical display and HOME resume not verified)"
COUNTS="KODI_GL_GATE_COUNTS compiled=14 drawn=14 rgba16=1 presents=120"
SHADER_PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
GX2GL_PIN="25fb14263e510e44e42ee523c5619dbfd0cd866e"
CAFE_PIN="fc444366ecf038914385e88dc2cc7903ef058a67"
SHADER_SHA="""6177c8fc94c51d05c25506bdd0a3a8ef106bc9d5c27efbf32d16465a91c2f192  system/shaders/GL/1.5/gl_shader_vert_default.glsl
86337b39c378b55a7f2ca49bf2132909ae8b7daf34f54538fe86ac0a7555e4b5  system/shaders/GL/1.5/gl_shader_vert.glsl
871142f092ff1dab4811856f25bcbdd02cc70b9ea3e754e5f8c1d8ffed399696  system/shaders/GL/1.5/gl_shader_frag_default.glsl
ddead1f8cc8f8bb7be44f2c3aff781acae5c7ba1d0e39dfefbc1064bc6aa9c5e  system/shaders/GL/1.5/gl_shader_frag_texture.glsl
95d6e5e3ea9727fae07afeedf3f90f397d0bb616e25dd9d77e453bfafb539806  system/shaders/GL/1.5/gl_shader_frag_texture_lim.glsl
51e3138dca27a6559b8fda7c0fecf1e408fe7e0b8a778f0035178aa0eed528f9  system/shaders/GL/1.5/gl_shader_frag_multi.glsl
e251183c2b8c8f5491659557a87c5c56c758df73b4f6829c7572567d989ed159  system/shaders/GL/1.5/gl_shader_frag_fonts.glsl
314b2cd47a1c9641628840f41ee28a9740ca38d513a1fb970f6907d1751ba0fa  system/shaders/GL/1.5/gl_shader_frag_texture_noblend.glsl
2fc5f1c708507d86f51845325435504263cdf455fa06d692f77cc0b8e6a659f5  system/shaders/GL/1.5/gl_shader_frag_multi_blendcolor.glsl
"""
ORIGINAL_MATRIX_SHA="""fc125b7da374bb8dc7f4c32fe5770e6c4a9b5269f142fcc58f8d91e89652b9dc  xbmc/rendering/MatrixGL.cpp
a3008a4c889f0c2bee908bf6ae69dc4774bfead65efbb1f5da02030396b7e4ab  xbmc/rendering/MatrixGL.h
798944ffbf20a490847c4f571ee30439955815d4ffc68f601e129f3f122f2947  xbmc/utils/TransformMatrix.h
5b564f237248af6a74339332dfed775ca683d69466d905f81cbb94e114b769bb  xbmc/utils/ColorUtils.h
5afec9085c2a9f953ed73e58de13d64f2b3c212115b21b58edb77feb03a3066e  xbmc/utils/Map.h
d90b22d8ba961184597fbcb5b0a6b90a5ab1d4fd039a545fdc18c49b1fd03bbf  xbmc/utils/GlobalsHandling.h
ace7b216c1579e2038d43d16b9e7c7a950ca53394c5403cd7b24f699f00ea2da  xbmc/ServiceBroker.h
b75cda7e8db8098735b7aed8c2f97b964e775370845fe2d970aca2fd07dc46ba  xbmc/system_gl.h
"""
STAGED_MATRIX_SHA="""f0407995cc26c361c892f30660bf02f0d579b54c6d8f5366fa86f7e8504241f2  rendering/MatrixGL.cpp
a3008a4c889f0c2bee908bf6ae69dc4774bfead65efbb1f5da02030396b7e4ab  rendering/MatrixGL.h
798944ffbf20a490847c4f571ee30439955815d4ffc68f601e129f3f122f2947  utils/TransformMatrix.h
5b564f237248af6a74339332dfed775ca683d69466d905f81cbb94e114b769bb  utils/ColorUtils.h
5afec9085c2a9f953ed73e58de13d64f2b3c212115b21b58edb77feb03a3066e  utils/Map.h
d90b22d8ba961184597fbcb5b0a6b90a5ab1d4fd039a545fdc18c49b1fd03bbf  utils/GlobalsHandling.h
ace7b216c1579e2038d43d16b9e7c7a950ca53394c5403cd7b24f699f00ea2da  ServiceBroker.h
aee82d1d819874ef29c22e9c68fe422c42d0f87cf1d3c4bfd0f269c28eeb83b4  system_gl.h
"""
MATRIX_PASS="KODI_GL_MATRIX_ORIGINAL_PASS checks=12 failure=0"
PIXEL=re.compile(r"KODI_GL_PIXEL (inner|outside_scissor|outside_quad) xy=(\d+),(\d+) got=(\d+),(\d+),(\d+),(\d+) expected=(\d+),(\d+),(\d+),(\d+) (PASS|FAIL)")
BACKGROUND=(.1,.2,.3,.4)

def quantize(c):
    return tuple(math.floor(max(0,min(1,x))*255+.5) for x in c)

def oracle(mode,limited):
    # Formule GLSL originali, indipendenti dai 'got'/'expected' riportati dal guest.
    t=(.6,.8,.4,.5)
    a=tuple(x/255 for x in (96,160,224,192))
    b=tuple(x/255 for x in (224,128,64,160))
    c=tuple(x/255 for x in (64,128,192,128))
    if mode==0: p=t
    elif mode in (1,2): p=tuple(x*y for x,y in zip(a,t))
    elif mode==3: p=tuple(x*y for x,y in zip(a,b))
    elif mode==4: p=(*c[:3],c[3]*128/255)
    elif mode==5: p=a
    elif mode==6: p=tuple(x*y*z for x,y,z in zip(a,b,t))
    else: raise ValueError(mode)
    if mode==2 and not limited:
        p=(*(max(0,min(1,(x*255-16)/219)) for x in p[:3]),p[3])
    elif mode!=2 and limited:
        p=(*((x*219+16)/255 for x in p[:3]),p[3])
    if mode!=5:
        alpha=p[3]
        p=(*(x*alpha+y*(1-alpha) for x,y in zip(p[:3],BACKGROUND[:3])),
           alpha*(1-BACKGROUND[3])+BACKGROUND[3])
    return quantize(p)

def pixels(mode,limited):
    return [("inner",16,16,oracle(mode,limited)),
            ("outside_scissor",6,16,quantize(BACKGROUND)),
            ("outside_quad",1,1,quantize(BACKGROUND))]

def sequence():
    seq=[MATRIX_PASS]
    for mode in range(7):
        for limited in range(2):
            seq.append(f"KODI_GL_SHADER_PASS mode={mode} limited={limited}")
            seq.extend(pixels(mode,limited))
    seq.extend(["KODI_GL_SHADERS_14_PASS","KODI_GL_GUI_PIXELS_PASS"])
    seq.extend(pixels(5,0))
    seq.extend(["KODI_GL_FBO_RGBA16_PASS",COUNTS,"KODI_GL_CLEANUP_COMPLETED",PASS])
    return seq

def check_sequence(markers):
    if not markers or not re.fullmatch(r"KODI_GL_CONTEXT max_texture=[0-9]+ version=.+",markers[0]):
        return False,"CONTEXT"
    if int(markers[0].split("max_texture=")[1].split()[0])<32:
        return False,"MAX_TEXTURE"
    expected=sequence()
    # I log diagnostici del compiler possono apparire fra i marker.
    actual=[m for m in markers[1:] if not m.startswith(("KODI_GL_SHADER_LOG ","KODI_GL_LINK_LOG "))]
    if len(actual)!=len(expected):
        return False,f"COUNT {len(actual)}/{len(expected)}"
    for idx,(got,want) in enumerate(zip(actual,expected)):
        if isinstance(want,str):
            if got!=want:
                return False,f"MARKER {idx}: {got} != {want}"
        else:
            label,x,y,reference=want
            match=PIXEL.fullmatch(got)
            if not match:
                return False,f"PIXEL_SYNTAX {idx}"
            g=match.groups()
            read=tuple(map(int,g[3:7]))
            guest_want=tuple(map(int,g[7:11]))
            if (g[0],int(g[1]),int(g[2]))!=(label,x,y) or g[11]!="PASS":
                return False,f"PIXEL_LABEL_OR_FAIL {idx}"
            if any(not 0<=v<=255 for v in read+guest_want):
                return False,f"PIXEL_RANGE {idx}"
            if any(abs(a-b)>1 for a,b in zip(guest_want,reference)):
                return False,f"PIXEL_GUEST_REFERENCE {idx} {guest_want} != {reference}"
            if any(abs(a-b)>3 for a,b in zip(read,reference)):
                return False,f"PIXEL_ORACLE {idx} {read} != {reference}"
    return True,None

def classify(log):
    markers=[];terminal=[];exits=[];unsupported=[]
    for i,line in enumerate(log.splitlines()):
        if "[OSConsole] " in line:
            m=line.split("[OSConsole] ",1)[1].strip()
            if m.startswith("KODI_GL_"):
                markers.append(m)
                if m.startswith(("KODI_GL_GATE_PASS ","KODI_GL_GATE_FAIL ")):
                    terminal.append((i,m))
        elif "The title terminated the process by calling coreinit.exit(" in line:
            exits.append((i,line.strip()))
        elif "unsupported" in line.lower():
            unsupported.append(line.strip())
    result={"markers":markers,"terminal":None,"status":"NO_GUEST_TERMINAL","guest_exit":[x[1] for x in exits],
            "unsupported_diagnostics":unsupported}
    if not terminal:return result
    if len(terminal)!=1 or terminal[0][1]!=PASS:
        result.update(status="GUEST_FAIL_OR_AMBIGUOUS",terminal="FAIL");return result
    ok,why=check_sequence(markers)
    if not ok:
        result.update(status="GUEST_ORACLE_MISMATCH",terminal="FAIL",oracle_error=why);return result
    if not exits:
        result["status"]="WAITING_FOR_GUEST_EXIT";return result
    if len(exits)!=1 or exits[0][0]<=terminal[0][0] or not exits[0][1].endswith(EXIT):
        result.update(status="GUEST_EXIT_MISMATCH",terminal="FAIL");return result
    result.update(status="GUEST_CORE_PASS",terminal="PASS",matrix_checks=12,shader_variants=14,pixel_checks=45,presents=120,
                  physical_display_verified=False,home_resume_verified=False)
    return result

def verify_artifact(artifact,source,rpx_sha):
    p=artifact/"kodi-wiiu-gl-gate.rpx"
    data=p.read_bytes()
    if len(data)!=3310610 or data[:7]!=b"\x7fELF\x01\x02\x01" or data[16:20]!=b"\xfe\x01\x00\x14":
        raise ValueError("RPX non corrispondente al build fissato")
    if gate.hash_file(p)!=rpx_sha:
        raise ValueError("SHA RPX diversa dal pin esterno")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(rpx_sha+"  "+p.name)!=1:
        raise ValueError("Manifest RPX incoerente")
    pins=["https://github.com/xbmc/xbmc/tree/"+SHADER_PIN,
          "https://github.com/vbarros22/gx2gl/tree/"+GX2GL_PIN,
          "https://github.com/vbarros22/CafeGLSL/tree/"+CAFE_PIN,
          "https://github.com/ulustario/Kodi-WiiU/tree/"+source]
    if (artifact/"source-pins.txt").read_text().splitlines()!=pins:
        raise ValueError("Pin sorgenti incoerenti")
    if (artifact/"original-gui-shaders.sha256").read_text()!=SHADER_SHA:
        raise ValueError("Sorgenti shader non corrispondenti agli SHA verificati")
    if (artifact/"original-matrix.sha256").read_text()!=ORIGINAL_MATRIX_SHA:
        raise ValueError("Sorgenti MatrixGL originali non corrispondenti agli SHA verificati")
    if (artifact/"staged-matrix.sha256").read_text()!=STAGED_MATRIX_SHA:
        raise ValueError("Staging MatrixGL non corrispondente agli SHA verificati")
    if gate.hash_file(artifact/"provider-trace.json")!="c881ffd329fe87fa55a6bf8368b6bc3b64cdb51b8333ef9e7f1ec78fe6190ba5":
        raise ValueError("Manifest dei provider diagnostici incoerente")
    symbols=(artifact/"linked-matrix-nm.txt").read_text()
    if not all(name in symbols for name in ("CMatrixGL::MultMatrixf","CMatrixGL::Project","glMatrixProject","glMatrixModview")):
        raise ValueError("Oggetto matrice originale non presente nel link")
    return p

def self_test():
    good=["KODI_GL_CONTEXT max_texture=8192 version=3.3"]
    for s in sequence():
        if isinstance(s,str):good.append(s)
        else:
            name,x,y,ref=s;v=",".join(map(str,ref))
            good.append(f"KODI_GL_PIXEL {name} xy={x},{y} got={v} expected={v} PASS")
    def log(lines,exit_line=EXIT):
        return "\n".join("[12:00:00] [OSConsole] "+l for l in lines)+"\n"+exit_line
    assert classify(log(good))["status"]=="GUEST_CORE_PASS"
    assert classify(log(good,""))["status"]=="WAITING_FOR_GUEST_EXIT"
    assert classify(log(good,EXIT.replace("(0)","(1)")))["status"]=="GUEST_EXIT_MISMATCH"
    for i in range(len(good)):
        assert classify(log(good[:i]+good[i+1:]))["status"]!="GUEST_CORE_PASS"
    mutated=good[:];idx=next(i for i,x in enumerate(good) if x.startswith("KODI_GL_PIXEL "));mutated[idx]=re.sub(r"got=\d+,\d+,\d+,\d+","got=0,0,0,0",mutated[idx])
    assert classify(log(mutated))["status"]=="GUEST_ORACLE_MISMATCH"
    assert classify(log(good+[PASS]))["status"]=="GUEST_FAIL_OR_AMBIGUOUS"
    assert classify("\n".join(good)+"\n"+EXIT)["status"]=="NO_GUEST_TERMINAL"
    print("KODI_GL_CLASSIFIER_HOST_TEST_PASS (solo classificatore)")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for x in ("cemu","artifact","output"):parser.add_argument("--"+x,type=Path)
    parser.add_argument("--source");parser.add_argument("--rpx-sha")
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.cemu,a.artifact,a.output,a.source,a.rpx_sha)):parser.error("specificare pin e directory")
    cemu=a.cemu.resolve()
    if cemu.stat().st_size!=gate.CEMU_BYTES or gate.hash_file(cemu)!=gate.CEMU_SHA:
        raise ValueError("AppImage non verificata")
    rpx=verify_artifact(a.artifact.resolve(),a.source,a.rpx_sha)
    a.output.mkdir(parents=True,exist_ok=True)
    icds=list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    modes=["vulkan","opengl"] if len(icds)==1 else ["opengl"]
    results=[]
    with tempfile.TemporaryDirectory(prefix="cemu-kodi-gl-") as temp:
        for mode in modes:
            # La cattura aggiuntiva è osservativa, avviene solo dopo FBO reale,
            # prima della fine dei 120 present. Non modifica classificazione.
            captured=False
            def observe(log):
                nonlocal captured
                r=classify(log)
                if not captured and "KODI_GL_FBO_RGBA16_PASS" in r["markers"] and not r["terminal"]:
                    captured=True
                    env={k:os.environ[k] for k in ("PATH","DISPLAY","XAUTHORITY","LANG","LC_ALL") if k in os.environ}
                    time.sleep(.35)
                    gate.capture(a.output/mode/"screen-after-fbo.png",env)
                return r
            gate.classify=observe
            result=gate.attempt(mode,cemu,rpx,a.output,300,Path(temp),icds[0] if len(icds)==1 else None)
            results.append(result)
            if result["status"]=="GUEST_CORE_PASS" or result["markers"] or result["guest_exit"]:break
    outcome={"release":"v2.6","cemu_sha256":gate.CEMU_SHA,"rpx_sha256":a.rpx_sha,
             "source":a.source,"attempts":results,
             "gui_gl_pass":any(r["status"]=="GUEST_CORE_PASS" for r in results)}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if outcome["gui_gl_pass"] else 1)

if __name__=="__main__":main()
