#!/usr/bin/env python3
"""Gate edge BGRA, ABI OSMutex e oracoli GL storici intatti su Cemu combinato verificato."""
import argparse,hashlib,importlib.util,json,shutil,sys,tempfile,time
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={
 CI/"cemu-verified-runtime/launcher.py":"eaade503baaf3d990787906730cbd9106c9706a8",
 CI/"gl-render-hidden-verified/gate.py":"93034ef166b12053dab44518b66fda49596bb585",
 CI/"gl-interpreter/gate.py":"50ee221b234c623620a157f0bde633ca8ce12e3f",
 CI/"gl-cemu/gate.py":"1206081cd156bf6b309f7f608c71c6f9bcfe386a",
 CI/"cemu/gate.py":"a930bfaba42258eecad4415845c82254de7b710a",
 CI/"cemu-clear-experiment/verify_clear_package.py":"c559ef2ec7b7a121d2d4f62776d061d6e0c035d3",
 CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
 CI.parent/"gate-gl/tests/gui_render_oracle.py":"5d31d8cbc14fac5c35b47f6c234162275679377d",
 CI.parent/"gate-gl/tests/gui_render_hidden_oracle.py":"aef4453c3b55b4436dcd22d8e29aa0a59dbc13b4",
 CI.parent/"gate-gl/tests/texture_edge_oracle.py":"aaf4200b9aac9dfca69186a59dd047fdf93490cd"
}
for p,want in PINS.items():
    raw=p.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:
        raise ValueError("Oracolo storico modificato "+str(p))
spec=importlib.util.spec_from_file_location("strict_hidden",CI/"gl-render-hidden-verified/gate.py")
strict=importlib.util.module_from_spec(spec);spec.loader.exec_module(strict)
legacy=strict.legacy;gl=strict.gl
sys.path.insert(0,str(CI.parent/"gate-gl/tests"))
import texture_edge_oracle as edge
sys.path.insert(0,str(CI/"cemu-clear-experiment"))
from verify_clear_package import verify
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
SOURCE="66892f2913b9e9ac697756b086c238181c2ac174"
RPX_SHA="ab91224bf989e989dbb08c675602f7f67fb32ab514d1ef990d84bf4e68b398f3"
RPX_SIZE=3421670
TITLE="ffffffffb18f212a"
NATIVE_RUN=52989619274
NATIVE_ARTIFACT=18340201059
NATIVE_ZIP="bdc645e8b85c9e037e4817611bd2dbd64721b0e0a891e1656451a6e1ca446267"
PATCHED_BINARY_SHA="ba04dc70cc6ffc3615020e291a960bdf4a4562267f9ade602cb6e87094dc77ea"
PATCHED_MANIFEST_SHA="ca9f09983d900dd10e0ca4dbfb882d625e29fa3a540ada40ff33ca987e404f40"
PATCHED_REFERENCE_RUN=52979250536
PATCHED_SOURCE="1d4e77e0c2fce7e39111dbded82a91b2132affd1"
PATCHED_ARTIFACT=18336475570
PATCHED_ZIP="8f5df539a867596c1d0a0457667005d6fa9f0655864f918f51c84d5ea684a84c"
def verify_run(run,artifacts,run_id,source,artifact_id,name,zip_sha):
    if (run.get("id"),run.get("head_sha"),run.get("conclusion"))!=(run_id,source,"success"):
        raise ValueError("Run esterna non corrispondente")
    found=[a for a in artifacts.get("artifacts",[]) if a.get("id")==artifact_id]
    if len(found)!=1:raise ValueError("Artefatto non univoco")
    a=found[0]
    if (a.get("name"),a.get("digest"),a.get("expired"))!=(name,"sha256:"+zip_sha,False):
        raise ValueError("Artefatto esterno non corrispondente")
    if (a.get("workflow_run") or {}).get("id")!=run_id or (a.get("workflow_run") or {}).get("head_sha")!=source:
        raise ValueError("Provenienza artefatto incoerente")
def verify_combined(package):
    actual=verify(package)
    if actual!=(PATCHED_BINARY_SHA,PATCHED_MANIFEST_SHA):raise ValueError("Provider combinato non corrispondente")
    return actual
def verify_deps(proof):
    if (proof.get("runtime_only"),proof.get("provider_binary_sha256"),proof.get("provider_manifest_sha256"),
        proof.get("ubuntu_contents_index_sha256"))!=(True,PATCHED_BINARY_SHA,PATCHED_MANIFEST_SHA,INDEX_SHA):
        raise ValueError("Provenienza runtime-only non corrispondente")
    rows=proof.get("actual_direct_sonames",{})
    if set(rows)!=set(SONAMES):raise ValueError("SONAME inattesi")
    for name,p in rows.items():
        if p.get("package")!=SONAMES[name] or p.get("architecture")!="amd64" or not p.get("version") or not p.get("loaded_path"):
            raise ValueError("Pacchetto reale non corrispondente "+name)
    extra=proof.get("extra_runtime_packages",{}).get("imagemagick",{})
    if not extra.get("version"):raise ValueError("Screenshot runtime non documentato")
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
        ("staged-graphic-context.sha256","92f4f7269cf4372d3f0819aa177fd1b8d694c9ce6d268e3c07946cc40e62abd8"),
        ("original-shader-class.sha256","066b0d64a1db7b92ffc0698bb6d7df922aa0b82e50cb63222d6e6d3eadd98ae6"),
        ("staged-shader-class.sha256","0bf21f6db1a1cd2fbdca6673c44a9423f7748d4a9711e06f67321445f0dfc3db"),
        ("original-real-shader.sha256","9c846561645d54ac2d86df4dbeecaef63f4db1202a78c493475a8d42da3c86b3"),
        ("staged-real-shader.sha256","6a0ec4e53ff51a4fe9780915a44c92a2261958ddd4722caee3978756677d85f1"),
        ("original-texture.sha256","a807498d2f5c15c557b06aabfb129275d1aa7b61f324000c4636b05a6b101a05"),
        ("staged-texture.sha256","7de7ec1fefc598dc9290c06bfa0495683f767c11eecf60a1dedafe2ea7f7c1fe"),
        ("original-gui-batch.sha256","5aef2a28e8bb51f5790d817a30fa51f1b9dc3eef1826830592e0cf01324ac756"),
        ("staged-gui-batch.sha256","f6d400e5b768612327761a676d3747404a7429ff90b199ef13e49cf740dc4841")]:
        if gl.gate.hash_file(artifact/path)!=expected:raise ValueError("Manifest GraphicContext/provider incoerente: "+path)
    for path,names in [
      ("linked-matrix-nm.txt",("CMatrixGL::MultMatrixf","CMatrixGL::Project","glMatrixProject","glMatrixModview")),
      ("linked-graphic-context-nm.txt",("CGraphicContext::ClipRect","CGraphicContext::SetClipRegion",
         "CGraphicContext::ScaleFinalCoords","pthread_create","pthread_join","OSInitMutex","OSLockMutex","OSTryLockMutex","OSUnlockMutex")),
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
        "GetChannelFromARGB","kodi_texture_probe::Run","kodi_texture_probe::RunDistinctEdge")),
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
    for path,expected in [
        ("native-lock-preprocessor.txt","f5e86f5f72a4fb237f7b31159bd6adfa4f882fe36f4f5dee881ab314604128e3"),
        ("texture-edge-source-proof.txt","26f42a43c05032b6c703eeefc348037a04c07d95a7d1c1ba0d2e06adb518bf1c"),
        ("texture-edge-host.log","e18eb7a5f76573787f61f34944909aff310c9d7e50717e6dce29e6d5fd94112b"),
        ("linked-graphic-context-nm.txt","f5774b39206dd047e131b2404d9104ddaa28308de9019014681d5a3a189ecfce"),
        ("linked-texture-nm.txt","aa5c9a4002e6f255ea1a9a8b9ef160906dc130709035148cff038b8fd2715112"),
        ("original-texture-nm.txt","ac88230ba4c6632a4d21043ad25f13e03942d7a8c36aaf5a57f605272eb6e261")]:
        if gl.gate.hash_file(artifact/path)!=expected:raise ValueError("Prova nuova texture/lock incoerente "+path)
    if "CTexture::ClampToEdge()" not in (artifact/"original-texture-nm.txt").read_text():
        raise ValueError("Corpo originale ClampToEdge non documentato")
    if "KODI_TEXTURE_EDGE_ORACLE_SELF_TEST_PASS markers=10 negative=25" not in buildlog:
        raise ValueError("Oracolo edge non documentato")
    if (artifact/"native-lock-preprocessor.txt").read_text()!="class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CWiiURecursiveMutex>\n":
        raise ValueError("ABI nativa OSMutex incoerente")
    return p

def verify_edge(log):
    if not edge.verify(log):return False
    markers=[line.split("[OSConsole] ",1)[1].strip()
             for line in log.splitlines() if "[OSConsole] " in line]
    edge_rows=[i for i,m in enumerate(markers) if m.startswith("KODI_TEXTURE_EDGE_")]
    batch_rows=[i for i,m in enumerate(markers) if m.startswith("KODI_GUI_BATCH_PHASE")]
    try:
        return len(edge_rows)==10 and markers.index(legacy.TEXTURE_PASS)<edge_rows[0]<edge_rows[-1]<batch_rows[0]
    except (ValueError,IndexError):return False
def self_test():
    legacy.gl.self_test();legacy.clip_self_test();legacy.shader_class_self_test()
    legacy.real_shader_self_test();legacy.texture_self_test();strict.batch_self_test()
    strict.render_oracle.self_test();strict.hidden_oracle.self_test();strict.render_order_self_test()
    edge.self_test()
    sample=[legacy.TEXTURE_PASS,edge.CPU]+[f"KODI_TEXTURE_EDGE_PIXEL xy={x},{y} got="+",".join(map(str,c)) for x,y,c in edge.SAMPLES]+[edge.FINAL,"KODI_GUI_BATCH_PHASE"]
    def fmt(rows):return "\n".join("[OSConsole] "+row for row in rows)
    assert verify_edge(fmt(sample))
    assert not verify_edge(fmt(sample[1:]))
    assert not verify_edge(fmt(sample[:-1]))
    assert not verify_edge(fmt(sample[1:-1]+[sample[0],sample[-1]]))
    assert not verify_edge(fmt([sample[0],sample[-1]]+sample[1:-1]))
    print("KODI_GL_EDGE_ORACLE_PREVIOUS_AND_NEW_SELF_TEST_PASS")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for x in ("package","artifact","output","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):
        parser.add_argument("--"+x,type=Path)
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof)):
        parser.error("specificare gli input immutabili")
    verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),NATIVE_RUN,SOURCE,NATIVE_ARTIFACT,"wiiu-gl-gate",NATIVE_ZIP)
    verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PATCHED_REFERENCE_RUN,PATCHED_SOURCE,PATCHED_ARTIFACT,"cemu-trap-clear-experiment-package",PATCHED_ZIP)
    verify_deps(json.loads(a.deps_proof.read_text()))
    package=a.package.resolve()
    verify_combined(package)
    launcher.verify_patched_package=verify_combined
    rpx=verify_artifact(a.artifact)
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
        target=Path(temp)/"code"/rpx.name;target.parent.mkdir()
        shutil.copyfile(rpx,target);shutil.copytree(a.artifact/"content",Path(temp)/"content")
        if gl.gate.hash_file(target)!=RPX_SHA:raise ValueError("Copia RPX incoerente")
        legacy.verify_content(Path(temp)/"content")
        runtime=launcher.run_guest(package,target,out,"interp",900,done,on_poll=observe,capture=True)
    log=runtime.pop("log")
    result=gl.classify(log)
    mode_ok=legacy.verify_mode(log) and launcher.mode_verified(log,"interp",lambda line:"KODI_GL_CONTEXT " in line)
    title_ok=("Generated placeholder TitleId: "+TITLE) in log
    clip_ok=legacy.verify_clip(log)
    shader_ok=legacy.verify_shader_class(log)
    real_ok=legacy.verify_real_shader(log)
    texture_ok=legacy.verify_texture(log)
    edge_ok=verify_edge(log)
    batch_ok=strict.verify_batch(log)
    render_ok=strict.verify_render(log)
    trap_ok="CEMU_PPC_TRAP_TAKEN" not in log
    host_ok=bool((runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0)
        and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED")
        and runtime["cemu_sha256"]==PATCHED_BINARY_SHA and runtime["manifest_sha256"]==PATCHED_MANIFEST_SHA)
    result.update(runtime,interpreter_mode_verified=mode_ok,expected_title_verified=title_ok,
                  graphic_context_verified=clip_ok,shader_class_verified=shader_ok,
                  original_gui_shader_verified=real_ok,original_texture_verified=texture_ok,
                  original_gui_batch_verified=batch_ok,original_gui_render_verified=render_ok,conditional_trap_not_taken_verified=trap_ok)
    if clip_ok:result.update(graphic_context_checks=14,software_clip_pixel_checks=4,osmutex_context_verified=True)
    if shader_ok:result.update(original_shader_compiled=14,original_shader_released=14,
        original_shader_invalid_checks=2,original_shader_roundtrip_checks=28,shader_file_lifecycle_verified=True)
    if real_ok:result.update(original_gui_shader_hardware_clip_verified=True,original_gui_shader_rotation_rejected=True,original_gui_shader_pixel_checks=5)
    if texture_ok:result.update(original_texture_cpu_layout_verified=True,original_texture_pixel_checks=8,
        original_texture_deferred_release_verified=True,original_drawquad_body_verified=True)
    if edge_ok:result.update(distinct_edge_pixel_checks=8,distinct_edge_cpu_layout_verified=True,distinct_edge_resource_lifecycle_verified=True)
    if batch_ok:result.update(original_gui_batch_phases=4,original_gui_batch_pixel_checks=36,
        original_gui_batch_quads=8,original_gui_batch_vertices=32,original_gui_batch_indices=48,
        original_resource_map_shared_owners_verified=True,original_gui_batch_deferred_release_verified=True)
    if render_ok:result.update(original_gui_render_phases=8,original_gui_render_pixel_checks=80,
        original_gui_render_quad_checks=52,original_gui_render_vertex_checks=208,original_gui_render_index_checks=312,
        original_gui_render_nine_slice_verified=True,original_gui_render_crop_clip_verified=True,
        original_gui_render_aspect_verified=True,original_gui_render_transform_rounding_verified=True,
        original_gui_render_hidden_border_verified=True,original_gui_render_hidden_no_draw_verified=True,original_gui_render_clear_only_verified=True,original_gui_render_deferred_release_verified=True)
    result.update(distinct_row_edge_padding_verified=edge_ok,compressed_texture_verified=False,
        mipmap_verified=False,gui_texture_complete_class_verified=False,guest_program_exception_callback_verified=False)
    passed=result["status"]=="GUEST_CORE_PASS" and mode_ok and title_ok and clip_ok and shader_ok and real_ok and texture_ok and edge_ok and batch_ok and render_ok and trap_ok and host_ok
    outcome={"release":"v2.6-experimental-trap+clear","cemu_sha256":PATCHED_BINARY_SHA,
             "manifest_sha256":PATCHED_MANIFEST_SHA,"patched_reference_run":PATCHED_REFERENCE_RUN,
             "source":SOURCE,"rpx_sha256":RPX_SHA,"native_run":NATIVE_RUN,"native_artifact":NATIVE_ARTIFACT,
             "native_zip_sha256":NATIVE_ZIP,"native_and_provider_external_provenance_verified":True,
             "runtime_only_deps_verified":True,"attempts":[result],"gui_render_and_edge_patched_interpreter_pass":passed,
             "physical_display_verified":False}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if passed else 1)

if __name__=="__main__":main()
