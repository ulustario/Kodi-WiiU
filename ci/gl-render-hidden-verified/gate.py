#!/usr/bin/env python3
"""Gate GUI Render e batch sul provider Cemu sperimentale gia' collaudato."""
import argparse
import importlib.util
import json
from pathlib import Path
import math
import re
import shutil
import sys
import tempfile
import time

# Riutilizza i classificatori pubblici dei gate originali senza modificarli
# e senza attivare un secondo workflow ufficiale.
spec=importlib.util.spec_from_file_location("legacy_gui",
    Path(__file__).resolve().parents[1]/"gl-interpreter"/"gate.py")
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
gl=legacy.gl
spec=importlib.util.spec_from_file_location("render_oracle",Path(__file__).resolve().parents[2]/"gate-gl"/"tests"/"gui_render_oracle.py")
render_oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(render_oracle)
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"gate-gl"/"tests"))
import gui_render_hidden_oracle as hidden_oracle
SOURCE="21d300e0e89f11ffa1781a88ef85767db2aea09f"
RPX_SHA="fc3b2932f5bdd8700058fbd5ae63d8ee94ad3af68457bc65b0a3da799c86d396"
RPX_SIZE=3422889
TITLE="ffffffff1cae7773"
PATCHED_BINARY_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PATCHED_MANIFEST_SHA="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
PATCHED_REFERENCE_RUN=52970184854

def verify_artifact(artifact):
    # Stessi manifest, SHA e controlli del gate GL precedente, ma senza
    # modificarne il pin storico (che attiverebbe un secondo workflow).
    p=artifact/"kodi-wiiu-gl-gate.rpx"
    data=p.read_bytes()
    if len(data)!=RPX_SIZE or data[:7]!=b"\x7fELF\x01\x02\x01" or data[16:20]!=b"\xfe\x01\x00\x14":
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
        ("staged-texture.sha256","cafdcca28607d14877fbeaa9af72ec8cd51c7b768b53b38f30e579bf1f0253f4"),
        ("original-gui-batch.sha256","5aef2a28e8bb51f5790d817a30fa51f1b9dc3eef1826830592e0cf01324ac756"),
        ("staged-gui-batch.sha256","f6d400e5b768612327761a676d3747404a7429ff90b199ef13e49cf740dc4841")]:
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
        "GetChannelFromARGB","kodi_texture_probe::Run")),
      ("linked-gui-batch-nm.txt",("CGUITextureGL::Begin","CGUITextureGL::Draw","CGUITextureGL::End",
        "CGUITextureGL::Clone","CGUITexture::Register","CTextureMap::Add","CTextureMap::GetTexture",
        "CTextureMap::Release","CTextureMap::Flush","CTextureArray::Free","CTextureArray::Add",
        "kodi_gui_batch_probe::Run","kodi_texture_platform::EnableShader",
        "CGUITexture::Render()","CGUITexture::CalculateSize","CGraphicContext::GetScalingPixelRatio",
        "kodi_gui_render_probe::Run","kodi_texture_platform::RenderResolution")),
      ("original-gui-batch-nm.txt",("CGUITexture::OrientateTexture","CGUITexture::GetOrientation"))]:
        symbols=(artifact/path).read_text()
        if not all(name in symbols for name in names):raise ValueError("Oggetto originale non presente nel link: "+path)
    # La directory content deve contenere esattamente i nove sorgenti fissati,
    # non una selezione sostitutiva o un caricamento finto.
    legacy.verify_content(artifact/"content")
    if gl.gate.hash_file(artifact/"cafe-cache-manifest.json")!="df6b5daf88195b807799064a92e19ab0cbf23863d3d22f250e7a81136b7d6dae":
        raise ValueError("Manifesto di cache nativa non corrispondente al run fissato")
    buildlog=(artifact/"build.log").read_text()
    if "KODI_CAFE_CACHE_RESTORED" not in buildlog or "4f4379f6d65893fb9493f3e27039bd8cecd2ff735fa7873a79a54e520ae4fb7f" not in buildlog:
        raise ValueError("Ripristino CafeGLSL del run fissato non attestato")
    if "KODI_MATHUTILS_WIIU_PORTABLE_HOST checks=21 failure=0" not in buildlog or "#define DISABLE_MATHUTILS_ASM_ROUND_INT" not in buildlog:
        raise ValueError("Guard architetturale MathUtils PPC non documentato")
    if "KODI_GUI_RENDER_HIDDEN_ORACLE_SELF_TEST_PASS markers=93 negative=195" not in buildlog:
        raise ValueError("Classificatore diagnostico visibilita' non documentato")
    return p


def prepare_layout(artifact,p,root):
    code=root/"code"; code.mkdir(parents=True)
    target=code/p.name
    shutil.copyfile(p,target)
    shutil.copytree(artifact/"content",root/"content")
    if gl.gate.hash_file(target)!=RPX_SHA:raise ValueError("Copia RPX incoerente")
    legacy.verify_content(root/"content")
    return target

BATCH_PHASE=re.compile(r"KODI_GUI_BATCH_PHASE phase=(\d+) mode=(\d+) vertices=8 indices=12 exact=1")
BATCH_PIXEL=re.compile(r"KODI_GUI_BATCH_PIXEL phase=(\d+) xy=(\d+),(\d+) got=(\d+),(\d+),(\d+),(\d+)")
BATCH_PASS="KODI_GUI_BATCH_PASS factory=1 clone=1 main_refs=1 diffuse_refs=1 map_released=1 owner_retained=1 diffuse_deferred=1 both_deferred=1 flushed=1 freed=1"
# Oracle indipendente: calcolo host dei quattro shader originali su texture
# 2x2 e orientamento trasposto; il guest riporta solo 'got'.
MODES=(2,1,3,4)
POSITIONS=((5,10),(11,10),(5,22),(11,22),(21,10),(27,10),(21,22),(27,22),(16,16))
EXPECTED=[
 ((255,64,32,255),(64,255,32,255),(32,64,255,255),(64,255,32,255),
  (255,64,32,255),(32,64,255,255),(64,255,32,255),(64,255,32,255)),
 ((109,42,42,179),(37,90,42,179),(25,42,70,179),(37,90,42,179),
  (109,42,42,179),(25,42,70,179),(37,90,42,179),(37,90,42,179)),
 ((255,32,32,255),(64,255,16,255),(16,64,255,255),(32,255,32,255),
  (255,32,32,255),(32,64,128,255),(32,255,32,255),(32,255,32,255)),
 ((109,33,42,179),(37,90,40,179),(19,42,70,179),(25,90,42,179),
  (109,33,42,179),(25,42,54,179),(25,90,42,179),(25,90,42,179))
]
def verify_batch(log):
    markers=[line.split("[OSConsole] ",1)[1].strip()
             for line in log.splitlines() if "[OSConsole] " in line]
    batch=[(i,m) for i,m in enumerate(markers) if m.startswith("KODI_GUI_BATCH_")]
    if len(batch)!=41 or batch[-1][1]!=BATCH_PASS:return False
    try:
        if not markers.index(legacy.TEXTURE_PASS)<batch[0][0]<batch[-1][0]<markers.index("KODI_GL_FBO_RGBA16_PASS"):
            return False
    except ValueError:return False
    for phase in range(4):
        m=BATCH_PHASE.fullmatch(batch[phase*10][1])
        if not m or tuple(map(int,m.groups()))!=(phase,MODES[phase]):return False
        for (_,line),(x,y),expected in zip(batch[phase*10+1:phase*10+10],POSITIONS,EXPECTED[phase]+((26,51,77,102),)):
            p=BATCH_PIXEL.fullmatch(line)
            if not p:return False
            ph,xx,yy,*got=map(int,p.groups())
            if (ph,xx,yy)!=(phase,x,y) or any(v<0 or v>255 for v in got):return False
            if any(abs(a-b)>3 for a,b in zip(got,expected)):return False
    return True

def batch_self_test():
    sample=[legacy.TEXTURE_PASS]
    for phase in range(4):
        sample.append(f"KODI_GUI_BATCH_PHASE phase={phase} mode={MODES[phase]} vertices=8 indices=12 exact=1")
        for (x,y),ref in zip(POSITIONS,EXPECTED[phase]+((26,51,77,102),)):
            sample.append(f"KODI_GUI_BATCH_PIXEL phase={phase} xy={x},{y} got="+",".join(map(str,ref)))
    sample.extend([BATCH_PASS,"KODI_GL_FBO_RGBA16_PASS"])
    def lines(markers):return "\n".join("[00] [OSConsole] "+m for m in markers)
    assert verify_batch(lines(sample))
    for i in range(len(sample)):assert not verify_batch(lines(sample[:i]+sample[i+1:]))
    wrong=list(sample);wrong[1]=wrong[1].replace("indices=12","indices=6")
    assert not verify_batch(lines(wrong))
    wrong=list(sample);wrong[2]=wrong[2].replace("255,64,32,255","0,0,0,0")
    assert not verify_batch(lines(wrong))
    wrong=list(sample);wrong[3],wrong[4]=wrong[4],wrong[3]
    assert not verify_batch(lines(wrong))
    wrong=list(sample);wrong[-2]=wrong[-2].replace("owner_retained=1","owner_retained=0")
    assert not verify_batch(lines(wrong))
    assert not verify_batch(lines(sample[:4]+[sample[3]]+sample[4:]))

def verify_render(log):
    if not hidden_oracle.verify(log):return False
    markers=[line.split("[OSConsole] ",1)[1].strip()
             for line in log.splitlines() if "[OSConsole] " in line]
    render=[i for i,m in enumerate(markers) if m.startswith("KODI_GUI_RENDER_")]
    try:
        return len(render)==93 and markers.index(BATCH_PASS)<render[0]<render[-1]<markers.index("KODI_GL_FBO_RGBA16_PASS")
    except ValueError:return False

def render_order_self_test():
    sample=[BATCH_PASS]
    for kind,value in render_oracle.expected():
        if kind=="pixel":
            p,x,y,c=value
            value=f"KODI_GUI_RENDER_PIXEL phase={p} xy={x},{y} got="+",".join(map(str,c))
        sample.append(value)
    sample=sample[:-1]+[hidden_oracle.MARK]+[f"KODI_GUI_RENDER_HIDDEN_PIXEL kind={k} got="+",".join(map(str,r)) for k,r in zip(hidden_oracle.KINDS,hidden_oracle.REFS)]+sample[-1:]
    sample.append("KODI_GL_FBO_RGBA16_PASS")
    def lines(markers):return "\n".join("[00] [OSConsole] "+m for m in markers)
    assert verify_render(lines(sample))
    assert not verify_render(lines(sample[1:]))
    assert not verify_render(lines(sample[:-1]))
    assert not verify_render(lines(sample[1:-1]+[BATCH_PASS,sample[-1]]))
    assert not verify_render(lines([sample[-1]]+sample[:-1]))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for x in ("package","artifact","output"):parser.add_argument("--"+x,type=Path)
    parser.add_argument("--source");parser.add_argument("--rpx-sha")
    a=parser.parse_args()
    if a.self_test:
        legacy.gl.self_test();legacy.clip_self_test();legacy.shader_class_self_test()
        legacy.real_shader_self_test();legacy.texture_self_test();batch_self_test();render_oracle.self_test();hidden_oracle.self_test();render_order_self_test()
        print("KODI_GUI_RENDER_HOST_TEST_PASS (solo classificatore)")
        return
    if not all((a.package,a.artifact,a.output,a.source,a.rpx_sha)):parser.error("specificare pin e directory")
    if a.source!=SOURCE or a.rpx_sha!=RPX_SHA:raise ValueError("Il controllo richiede l'RPX Render fissato")
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"cemu-verified-runtime"))
    from launcher import verify_patched_package,run_guest,mode_verified
    package=a.package.resolve()
    # La verifica condivisa e' quella del pacchetto realmente provato.
    verify_patched_package(package)
    if gl.gate.hash_file(package/"Cemu")!=PATCHED_BINARY_SHA or gl.gate.hash_file(package/"SHA256SUMS")!=PATCHED_MANIFEST_SHA:
        raise ValueError("Binario/manifest patch non corrispondenti al run di riferimento")
    rpx=verify_artifact(a.artifact.resolve())
    a.output.mkdir(parents=True,exist_ok=True)
    out=a.output/"vulkan";out.mkdir(exist_ok=True)
    captured=False
    def observe(log,env):
        nonlocal captured
        r=gl.classify(log)
        if not captured and "KODI_GL_FBO_RGBA16_PASS" in r["markers"] and not r["terminal"]:
            captured=True;time.sleep(.35);gl.gate.capture(out/"screen-after-fbo.png",env)
    def done(log):return bool(gl.classify(log)["terminal"])
    with tempfile.TemporaryDirectory(prefix="kodi-gui-render-layout-") as temp:
        target=prepare_layout(a.artifact.resolve(),rpx,Path(temp)/"title")
        runtime=run_guest(package,target,out,"interp",900,done,on_poll=observe,capture=True)
    log=runtime.pop("log")
    result=gl.classify(log)
    mode_ok=legacy.verify_mode(log) and mode_verified(log,"interp",lambda line:"KODI_GL_CONTEXT " in line)
    title_ok=("Generated placeholder TitleId: "+TITLE) in log
    clip_ok=legacy.verify_clip(log)
    shader_ok=legacy.verify_shader_class(log)
    real_ok=legacy.verify_real_shader(log)
    texture_ok=legacy.verify_texture(log)
    batch_ok=verify_batch(log)
    render_ok=verify_render(log)
    trap_ok="CEMU_PPC_TRAP_TAKEN" not in log
    host_ok=bool((runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0)
        and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED")
        and runtime["cemu_sha256"]==PATCHED_BINARY_SHA and runtime["manifest_sha256"]==PATCHED_MANIFEST_SHA)
    result.update(runtime,interpreter_mode_verified=mode_ok,expected_title_verified=title_ok,
                  graphic_context_verified=clip_ok,shader_class_verified=shader_ok,
                  original_gui_shader_verified=real_ok,original_texture_verified=texture_ok,
                  original_gui_batch_verified=batch_ok,original_gui_render_verified=render_ok,conditional_trap_not_taken_verified=trap_ok)
    if clip_ok:result.update(graphic_context_checks=14,software_clip_pixel_checks=4)
    if shader_ok:result.update(original_shader_compiled=14,original_shader_released=14,
        original_shader_invalid_checks=2,original_shader_roundtrip_checks=28,shader_file_lifecycle_verified=True)
    if real_ok:result.update(original_gui_shader_hardware_clip_verified=True,original_gui_shader_rotation_rejected=True,original_gui_shader_pixel_checks=5)
    if texture_ok:result.update(original_texture_cpu_layout_verified=True,original_texture_pixel_checks=8,
        original_texture_deferred_release_verified=True,original_drawquad_body_verified=True)
    if batch_ok:result.update(original_gui_batch_phases=4,original_gui_batch_pixel_checks=36,
        original_gui_batch_quads=8,original_gui_batch_vertices=32,original_gui_batch_indices=48,
        original_resource_map_shared_owners_verified=True,original_gui_batch_deferred_release_verified=True)
    if render_ok:result.update(original_gui_render_phases=8,original_gui_render_pixel_checks=80,
        original_gui_render_quad_checks=52,original_gui_render_vertex_checks=208,original_gui_render_index_checks=312,
        original_gui_render_nine_slice_verified=True,original_gui_render_crop_clip_verified=True,
        original_gui_render_aspect_verified=True,original_gui_render_transform_rounding_verified=True,
        original_gui_render_hidden_border_verified=True,original_gui_render_hidden_no_draw_verified=True,original_gui_render_clear_only_verified=True,original_gui_render_deferred_release_verified=True)
    result.update(distinct_row_edge_padding_verified=False,compressed_texture_verified=False,
        mipmap_verified=False,gui_texture_complete_class_verified=False,guest_program_exception_callback_verified=False)
    passed=result["status"]=="GUEST_CORE_PASS" and mode_ok and title_ok and clip_ok and shader_ok and real_ok and texture_ok and batch_ok and render_ok and trap_ok and host_ok
    outcome={"release":"v2.6-experimental-trap","cemu_sha256":PATCHED_BINARY_SHA,
             "manifest_sha256":PATCHED_MANIFEST_SHA,"patched_reference_run":PATCHED_REFERENCE_RUN,
             "source":SOURCE,"rpx_sha256":RPX_SHA,"attempts":[result],"gui_render_hidden_patched_interpreter_pass":passed,
             "physical_display_verified":False}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if passed else 1)

if __name__=="__main__":main()
