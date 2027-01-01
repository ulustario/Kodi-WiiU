#!/usr/bin/env python3
"""Gate GUIImage locale navigazione/render/touch, oracoli GL e XBT storici intatti."""
import argparse,hashlib,importlib.util,json,re,shutil,sys,tempfile,time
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
 CI.parent/"gate-gl/tests/texture_edge_oracle.py":"aaf4200b9aac9dfca69186a59dd047fdf93490cd",
 CI/"gl-texture-edge-verified/gate.py":"7e958cd0f18100a8a5ac350476fa4058da26218d",
 CI.parent/"gate-gl/local-bundle/oracle.py":"ed6e1f48566a4fafe129545cf67b1f312b82ab9e",
 CI.parent/"kodi-xbt-manager-gate/tests/oracle.py":"60df6afa28a6e59c4d280b34447363bdfaefc4ce",
 CI.parent/"kodi-xbt-unpack-gate/tests/oracle.py":"dc5793a52bc0f783d879b84631b8a6f8083b6f03",
 CI.parent/"kodi-xbt-gate/tests/oracle.py":"9955769ed4b39709b5082fe27b1f0c26427fc316",
 CI/"gl-local-bundle-verified/gate.py":"a7d08a2c81cffb2df0c6d4d0f1c72856a21adf5b",
 CI.parent/"gate-gl/gui-manager-local/oracle.py":"6057a6434c31ba48994993c88889744c88927a7a",
 CI.parent/"gate-gl/gui-control-local/oracle.py":"a1788d36e54bfeff605f1350ed49d2f82d5e0184",
 CI/"gl-gui-manager-verified/gate.py":"bff295c6a082ea6a4ac1bac197266e8bce0137b9",
 CI/"gl-gui-control-verified/gate.py":"cd6e0690f450afac7eff4b2f7e19850683a71133",
 CI.parent/"gate-gl/gui-image-local/oracle.py":"11a0e4877b1986946515dc9d6c9109795306a241"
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
spec=importlib.util.spec_from_file_location("bundle_oracle",CI.parent/"gate-gl/local-bundle/oracle.py")
bundle=importlib.util.module_from_spec(spec);spec.loader.exec_module(bundle)
spec=importlib.util.spec_from_file_location("gui_manager_oracle",CI.parent/"gate-gl/gui-manager-local/oracle.py")
gui_manager=importlib.util.module_from_spec(spec);spec.loader.exec_module(gui_manager)
spec=importlib.util.spec_from_file_location("gui_control_oracle",CI.parent/"gate-gl/gui-control-local/oracle.py")
gui_control=importlib.util.module_from_spec(spec);spec.loader.exec_module(gui_control)
spec=importlib.util.spec_from_file_location("image_ui_oracle",CI.parent/"gate-gl/gui-image-local/oracle.py")
image_ui=importlib.util.module_from_spec(spec);spec.loader.exec_module(image_ui)
spec=importlib.util.spec_from_file_location("manager_oracle",CI.parent/"kodi-xbt-manager-gate/tests/oracle.py")
manager=importlib.util.module_from_spec(spec);spec.loader.exec_module(manager)
sys.path.insert(0,str(CI/"cemu-clear-experiment"))
from verify_clear_package import verify
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
SOURCE="a1edbc41c8f6871e8fbb91b6b3b527d206aece9b"
RPX_SHA="92195911043ee8cfb079bdccc0bc458519758c05cdf12f47fd076bf929b77ae6"
RPX_SIZE=3858926
TITLE="ffffffff69783c1e"
NATIVE_RUN=53138386897
NATIVE_ARTIFACT=18401327707
NATIVE_ZIP="4164f46e2f09d074d60272b50173f70f122bcbaa89598ce10d47456e502acb1c"
PATCHED_BINARY_SHA="ba04dc70cc6ffc3615020e291a960bdf4a4562267f9ade602cb6e87094dc77ea"
PATCHED_MANIFEST_SHA="ca9f09983d900dd10e0ca4dbfb882d625e29fa3a540ada40ff33ca987e404f40"
PATCHED_REFERENCE_RUN=52979250536
PATCHED_SOURCE="1d4e77e0c2fce7e39111dbded82a91b2132affd1"
PATCHED_ARTIFACT=18336475570
PATCHED_ZIP="8f5df539a867596c1d0a0457667005d6fa9f0655864f918f51c84d5ea684a84c"
IMAGE_HASHES={
  "gui-image/canonical-source-proof.txt": "95bd4c51115e0c0a8c9efa1ece3a188f16553d8f8af630aaa3bb2d719b0a46b5",
  "gui-image/control-graphics-source-proof.txt": "a94204bb88a0a52ad768e79d23f2523198bcbd8713188b3cbb2c6d3f697824e3",
  "gui-image/control-source-proof.txt": "9ceb674f1754ffe2d5ac90b6b8890dc360c1ce14b0a6654b23400f7dd2314a09",
  "gui-image/fail-closed-camera.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "gui-image/fail-closed-stereo.log": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "gui-image/graphics-host.log": "6cd889a431b34c09399be9fe8583c0744380b5cafd8b457915beaa7f2abfe1b4",
  "gui-image/gui-action-source-proof.txt": "57f69ca601cbcd6e8eb7dbbe9d7123fe410be6d6eae3431ea64b08abddd4bfc7",
  "gui-image/host.log": "8d9174fdc1c86f9cbf21982526280e39923835e13d0b1cf6e8ec3c954923d5fd",
  "gui-image/image-source-proof.txt": "eb0d9992ca810c44f31fe69afffbca64efece0b6f0b6d3f59954b1e3e9039d69",
  "gui-image/input-source-proof.txt": "74f17a3eeb4abb723b12d739e49ba9f1aaa6f6d053c3302e96fb96c422e17d9e",
  "gui-image/keymap-source-proof.txt": "f6fc261f251fad1f1110758270fcc45a67eb9ac49dd6cbbdc572942559c3c8c3",
  "gui-image/label-source-proof.txt": "c65ad6cbf948d47015d665af72f68174f1c3aaf822403b8ae8a6744b1fe0603d",
  "gui-image/linked-nm.txt": "3aad8a592accb9e7c580c3f00a841e1d660b00f6b7fe0ec166a39621633764fd",
  "gui-image/touch-source-proof.txt": "d74beb4c78b148cffa9da5b39d1d436c0bd91b73051c1b7c4c2f8e820feb1d3e",
  "gui-image/visible-source-proof.txt": "1f4cab143f26f78352b7c5c3fafff421e2299fc2749577271fe8a4bcdb110c1c",
  "gui-image/xml/installed.sha256": "5d57c3428a149de2d43cac71a6264e01a46ac3f337d60ff3200ed27b37a769a1",
  "gui-image/xml/tinyxml-LICENSE.txt": "78863366be287efcd16778469b25d425ae821020432c9035b025274d4f253b40",
  "gui-image/xml/tinyxml2-LICENSE.txt": "9332252e9b9e46db8285d4a3f0bf25f139bf1dca6781b956d57f2302efca6432",
  "gui-image/xml/xml-archive-headers.txt": "817ce3b323da072d1800bce637b74b39716deb1764de03d7651939425ff0d194",
  "gui-image/xml/xml-identity.txt": "c2f0d8ab5838819e7b81743d0397eda32d62067155f33096aab09933e30d2ddb",
  "build.log": "657db6887c1ee29ed0278ace32def3712fffd20a423c2ee8b4f0bf8039dcae0a"
}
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
    verify_content(artifact/"content",artifact/"local-bundle/fixtures.sha256")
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
        ("linked-graphic-context-nm.txt","43e507b12c030318d399356d117ada4ce92fd7d7b970d56e65b857911c12c5e8"),
        ("linked-texture-nm.txt","ae6db348e44de400f9205dd01da5d6086e3361ff6f9e3bcd209fe294d6d14e70"),
        ("original-texture-nm.txt","ac88230ba4c6632a4d21043ad25f13e03942d7a8c36aaf5a57f605272eb6e261")]:
        if gl.gate.hash_file(artifact/path)!=expected:raise ValueError("Prova nuova texture/lock incoerente "+path)
    if "CTexture::ClampToEdge()" not in (artifact/"original-texture-nm.txt").read_text():
        raise ValueError("Corpo originale ClampToEdge non documentato")
    if "KODI_TEXTURE_EDGE_ORACLE_SELF_TEST_PASS markers=10 negative=25" not in buildlog:
        raise ValueError("Oracolo edge non documentato")
    if (artifact/"native-lock-preprocessor.txt").read_text()!="class CCriticalSection : public XbmcThreads::CountingLockable<XbmcThreads::CWiiURecursiveMutex>\n":
        raise ValueError("ABI nativa OSMutex incoerente")
    for path,expected in [
        ("local-bundle/bundle-source-proof.txt","7c3a4019548090edf90a26cd5782be544e6be307030d5566cbab21db9ea64631"),
        ("local-bundle/clog-source-proof.txt","5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a"),
        ("local-bundle/fmt-LICENSE.rst","825c9324e70f8c839c8ba910543dd4a7daee243b86ef960594c11381a19980b8"),
        ("local-bundle/fixtures.sha256","803b2d35e2dfc78c96c64d498b08f88cda431e671fcce56c75560dee443ad51e"),
        ("local-bundle/host.log","9b2a3db1a8a0f8ba43c0bfaccb54b68a17ef360ab58e8bbe43befe59c8d45e6d"),
        ("local-bundle/installed.sha256","f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48"),
        ("local-bundle/linked-nm.txt","4b111386067d652b844ebee3c524260726f891b7e291f33184687c51d20c2ee0"),
        ("local-bundle/log-deps-identity.txt","7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7"),
        ("local-bundle/lzo/LZO-COPYING","8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643"),
        ("local-bundle/lzo/identity.txt","cfcdd5bd761dd89eee82611371969b3ec0389724e1377bb462b824c776fc57bf"),
        ("local-bundle/lzo/installed.sha256","38deb75425794b6e6d1df0381dbf9220a9eba6ed9e11c13529db7f1ef123cb02"),
        ("local-bundle/lzo/lzo-archive-headers.txt","ab6f7ec128188735ebccff0d26093f95ac11f25d0997a9966ff7fb927ec6a070"),
        ("local-bundle/lzo/lzo-archive-members.txt","bdbba3e0ba9fa1dfe2224f32fe3957a1657a33f9bde68f522fa6feaad063e458"),
        ("local-bundle/lzo/lzo-archive.sha256","f1de1964ec4d82f40394f25068eff2c4fc23460cce66cb9e5ac9e43700520e38"),
        ("local-bundle/manager-source-proof.txt","bfd07ad3798a3d116de5748744e7008e7cb347402ea8459c2fd9d0f0f271ac54"),
        ("local-bundle/original-nm.txt","4e15abdfe0b661ee25a1d538b2da9dc98906aee8b7850e4a348be7d0dc455754"),
        ("local-bundle/original-xbt.sha256","593f06a89f6d363f312eb4523fed33f943d6507cd9da722f3c83a7f180b40aa4"),
        ("local-bundle/spdlog-LICENSE","a7241a379cb98d37788f82c2fc2e484c3ae85dae881fd3406f0637644850926f"),
        ("local-bundle/spdlog-patch-proof.txt","d235ed2290867be2cb0b26e8c574b4251f406a0592855aca6986f5ca215d7ab2"),
        ("local-bundle/staged-xbt.sha256","53cd96aca2e383c9da7fcba05774244a0ae44306aae4cbe342d0f6aac54830a1"),
        ("local-bundle/target-archive-headers.txt","baf68aae2479c0da35183adb2c660938fbf5bf9353111233a956b70db639be98"),
    ]:
        if gl.gate.hash_file(artifact/path)!=expected:raise ValueError("Prova bundle incoerente "+path)
    host=(artifact/"local-bundle/host.log").read_text()
    if "BUNDLE_LAYOUT_HOST_PASS checks=17\n" not in host or "BUNDLE_FIXTURES_HOST_PASS checks=21\n" not in host:
        raise ValueError("Host bundle non verificato")
    linked=(artifact/"local-bundle/linked-nm.txt").read_text()
    for symbol in ("CTextureBundleXBT::LoadTexture","CTextureBundleXBT::LoadAnim","CTextureBundleXBT::OpenLocalBundle",
                   "CXbtManager::GetReader","CXbtManager::Release","CXBTFReader::Load","lzo1x_decompress_safe",
                   "CLog::GetInstance","kodi_local_bundle::Run","OSInitMutex","OSLockMutex","OSUnlockMutex"):
        if symbol not in linked:raise ValueError("Simbolo locale mancante "+symbol)
    if "CURL::Parse(" in linked or "CURL::Get()" in linked:raise ValueError("Confine locale violato")
    archive=(artifact/"local-bundle/lzo/lzo-archive-headers.txt").read_text()
    for pattern in (r"Class:\s+ELF32",r"Data:\s+[^\n]*big endian",r"Machine:\s+PowerPC",r"Type:\s+REL"):
        if len(re.findall(pattern,archive))!=67:raise ValueError("LZO architettura inattesa")
    if "79bb9af97651b637dca0c1b8ba5d0e1ce0b784d8c43b26500933228cee4d8d91" not in (artifact/"local-bundle/lzo/lzo-archive.sha256").read_text():
        raise ValueError("LZO SHA inattesa")
    for marker in ("KODI_LZO_STATIC_PREFIX_CACHE_VALID","KODI_WIIU_PLATFORM_LOG_LIBRARY_CACHE_VALID",
                   "KODI_LOCAL_BUNDLE_ORACLE_SELF_TEST_PASS markers=77 roi=32 negative=156"):
        if marker not in buildlog:raise ValueError("Build prova mancante "+marker)
    # Il nuovo header completo sostituisce la precedente proiezione CTextureMap/Array:
    # conserviamo il vecchio manifesto di stage e attestiamo il file finale separatamente.
    for path,expected in [
        ("gui-manager/host.log","5001e65bf2e7f39c45cd10b67a29de5cd40374ab5c4115636fc05508570ab2e8"),
        ("gui-manager/linked-nm.txt","0498af195ccc1c6a57e837cc891366aec3d8ee49d83ca2cc5c88aeccdfb3420f"),
        ("gui-manager/manager-source-proof.txt","c6bc35961672f148a591230a93279bb71228d1875cdb64ed7a2bfcd8d5142b32"),
        ("gui-manager/original-nm.txt","5612033ccd0b3d9d41f37f974137b6658c968914bf7b1f7254a25e34f17b93eb"),
        ("gui-manager/wrapper-source-proof.txt","bfe120a6d09c570337b3265f103153c9a35aeb16f3ec94ecdc58d2a9da0cf961"),
    ]:
        if gl.gate.hash_file(artifact/path)!=expected:raise ValueError("Prova GUI manager incoerente "+path)
    host=(artifact/"gui-manager/host.log").read_text()
    for marker in ("relative PASS","mixed_case PASS","KODI_WRAPPER_LOCAL_HOST PASS checks=14","Texture bundle has changed, reloading"):
        if marker not in host:raise ValueError("Prova host GUI manager mancante "+marker)
    linked=(artifact/"gui-manager/linked-nm.txt").read_text()
    for name in ("CGUITextureManager::Load","CGUITextureManager::HasTexture","CGUITextureManager::OpenLocalBundle",
                 "CGUITextureManager::ReleaseTexture","CGUITextureManager::FreeUnusedTextures","CGUITextureManager::ReleaseHwTexture",
                 "CGUITextureManager::Cleanup","CTextureBundle::LoadTexture","CTextureBundle::LoadAnim",
                 "CTextureBundle::GetTexturesFromPath","CTextureBundle::HasFile","CTextureBundleXBT::HasFile","kodi_gui_manager_local::Run"):
        if name not in linked:raise ValueError("Simbolo GUI manager mancante "+name)
    if "KODI_GUI_MANAGER_ORACLE_SELF_TEST_PASS markers=61 roi=24 negative=124" not in buildlog:
        raise ValueError("Oracolo GUI manager mancante")
    # Nuova prova classe reale, nessuna sostituzione delle prove precedenti.
    for path,expected in [
        ("gui-control/anim-source/animation_original.cpp","117e58e162c7a93d5061bcf35d2347c22705ae26d1464054f84b16a8a59c0f7d"),
        ("gui-control/anim-source/proof.txt","99fcbd7bb1e05f47f862dc21d0b0d49b2fd60b23400d95fda4e254c019ee0dae"),
        ("gui-control/control-source-proof.txt","2d0fb17c697ced256af4995fda159099e5bcfd0bf0030619d0208db4c6ad517b"),
        ("gui-control/host.log","cbd319975fc2c0f7d03dae797e12958f05bd536f2e88e4167b7ea525e6594e94"),
        ("gui-control/linked-nm.txt","5ec48aa2947e85b87375549e474cd0d8d8a15cfa40ef269eb3a1b4389a512301"),
        ("gui-control/original-nm.txt","7b9f9ca4f6a13c3a622f98e2934630539eb3721e3255624a9d1defbde21e989e"),
    ]:
        if gl.gate.hash_file(artifact/path)!=expected:raise ValueError("Prova GUI control incoerente "+path)
    if "KODI_ORIGINAL_ANIM_TIMING_HOST PASS checks=18" not in buildlog or "KODI_GUI_CONTROL_ORACLE_SELF_TEST_PASS markers=83 roi=48 hidden=3 negative=169" not in buildlog:
        raise ValueError("Prova host controllo/timing assente")
    linked=(artifact/"gui-control/linked-nm.txt").read_text()
    for symbol in ("CGUITexture::AllocResources","CGUITexture::FreeResources","CGUITexture::Process",
                   "CGUITexture::SetFileName","CGUITexture::UpdateAnimFrame","CGUITexture::AllocateOnDemand",
                   "kodi_gui_local_control::Manager","kodi_gui_control_probe::Run"):
        if not re.search(r"^[0-9a-f]+ T "+re.escape(symbol),linked,re.M):raise ValueError("Simbolo controllo non collegato "+symbol)
    # Screen e' aggiuntivo; tutti i controlli precedenti sopra rimangono eseguiti.
    for path,expected in IMAGE_HASHES.items():
        if gl.gate.hash_file(artifact/path)!=expected:raise ValueError("Prova Screen incoerente "+path)
    if not image_ui.verify_host((artifact/"gui-image/graphics-host.log").read_text()):raise ValueError("Oracolo grafico host fallito")
    for marker in ("KODI_IMAGE_UI_HOST_SYNTAX_PASS","KODI_CONTROL_GRAPHICS_ORACLE_HOST_PASS checks=14","KODI_CONTROL_GRAPHICS_BOUNDARY_FAIL_CLOSED --camera rc=134","KODI_CONTROL_GRAPHICS_BOUNDARY_FAIL_CLOSED --stereo rc=134","KODI_IMAGE_UI_ORACLE_SELF_TEST_PASS checks=23 pixels=31 original_physical_not_verified","KODI_WIIU_SETTINGS_XML_PREFIX_REUSE"):
        if marker not in buildlog:raise ValueError("Prova Screen mancante "+marker)
    linked=(artifact/"gui-image/linked-nm.txt").read_text()
    for name in ("CGUIImage::Process","CGUIImage::Render","CGUIImage::OnMessage","CGUIControl::DoProcess","CGUIControl::DoRender","CGUIControl::Navigate","CGUIControl::SendMouseEvent","CGUIInfoLabel::Parse","CGUIAction::ExecuteActions","CGraphicContext::GenerateAABB","CTouchTranslator::TranslateTouchAction","CGenericTouchInputHandler::HandleTouchInput","kodi_touch_route::RouteTouch","VPADRead","VPADGetTPCalibratedPointEx"):
        if name not in linked:raise ValueError("Simbolo Screen mancante "+name)
    return p


def verify_content(content,manifest):
    # Stessi nove shader byte-per-byte, con soli ventuno XBT sintetici aggiunti.
    if gl.gate.hash_file(manifest)!="803b2d35e2dfc78c96c64d498b08f88cda431e671fcce56c75560dee443ad51e":
        raise ValueError("Manifesto XBT non corrispondente")
    expected={Path(path):sha for sha,path in (line.split(None,1) for line in gl.SHADER_SHA.splitlines())}
    assert len(expected)==9
    for line in manifest.read_text().splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  ([a-z0-9-]+\.xbt)",line)
        if not m:raise ValueError("Fixture XBT inattesa")
        p=Path("xbt-fixtures")/m[2]
        if p in expected:raise ValueError("Doppia fixture")
        expected[p]=m[1]
    actual={p.relative_to(content) for p in content.rglob("*") if p.is_file()}
    if len(expected)!=30 or actual!=set(expected):raise ValueError("Contenuto reale inatteso")
    for p,want in expected.items():
        f=content/p
        if f.is_symlink() or gl.gate.hash_file(f)!=want:raise ValueError("Contenuto alterato "+str(p))

ERRORS=["Error loading texture: textures/"+n+".png: Invalid local BGRA layout" for n in ("short","huge","dxt","duration")]+["Error loading texture: textures/"+n+".png: Decompression error" for n in ("lzo-bad","anim-bad")]
def verify_bundle(log):
    if not bundle.verify(log):return False
    rows=log.splitlines()
    def indices(mark):return [i for i,l in enumerate(rows) if "[OSConsole] "+mark in l]
    start,end=indices(manager.START),indices(manager.FINAL)
    bs,be=indices("KODI_LOCAL_BUNDLE_START provider=actual_GX2GL_XBT_LZO"),indices("KODI_LOCAL_BUNDLE_PASS")
    rp,fp=indices("KODI_GUI_RENDER_PASS "),indices("KODI_GL_FBO_RGBA16_PASS")
    if not all(len(x)==1 for x in (start,end,bs,be,rp,fp)):return False
    if not rp[0]<start[0]<end[0]<bs[0]<be[0]<fp[0]:return False
    if not manager.verify("\n".join(rows[start[0]:end[0]+1]),guest=True):return False
    # Sink fmt host usa ERROR, sink nativo verificato usa error; il messaggio resta esatto.
    pattern=re.compile(r"(?:ERROR|error) <general>: (Error loading texture: .*)$")
    actual=[]
    for line in rows[bs[0]:be[0]+1]:
        if "[OSConsole] " not in line:continue
        match=pattern.search(line)
        if match:actual.append(match.group(1))
    return actual==ERRORS

def verify_gui_manager(log):
    if not gui_manager.verify(log):return False
    rows=log.splitlines()
    def indices(mark):return [i for i,l in enumerate(rows) if "[OSConsole] "+mark in l]
    prior,start,end,final=indices("KODI_LOCAL_BUNDLE_PASS"),indices("KODI_GUI_MANAGER_START provider=actual_GX2GL_XBT"),indices("KODI_GUI_MANAGER_PASS"),indices("KODI_GL_FBO_RGBA16_PASS")
    if not all(len(x)==1 for x in (prior,start,end,final)):return False
    if not prior[0]<start[0]<end[0]<final[0]:return False
    # Nessun cleanup forzato o rilascio sconosciuto nel vero manager.
    return not any("Having to cleanup texture" in l or "Unable to release texture" in l for l in rows[start[0]:end[0]+1])

def verify_gui_control(log):
    if not gui_control.verify(log):return False
    rows=log.splitlines()
    def indices(mark):return [i for i,l in enumerate(rows) if "[OSConsole] "+mark in l]
    prior,start,end,final=indices("KODI_GUI_MANAGER_PASS"),indices("KODI_GUI_CONTROL_START provider=actual_local_manager"),indices("KODI_GUI_CONTROL_PASS"),indices("KODI_GL_FBO_RGBA16_PASS")
    if not all(len(x)==1 for x in (prior,start,end,final)):return False
    if not prior[0]<start[0]<end[0]<final[0]:return False
    return not any("Having to cleanup texture" in l or "Unable to release texture" in l for l in rows[start[0]:end[0]+1])

def verify_image_ui(log):
    if not image_ui.verify(log,guest=True):return False
    rows=log.splitlines()
    def indices(mark):return [i for i,l in enumerate(rows) if "[OSConsole] "+mark in l]
    prior,start,end,final=indices("KODI_GUI_CONTROL_PASS"),indices("KODI_IMAGE_UI_START provider=actual_image_screen"),indices("KODI_IMAGE_UI_PASS"),indices("KODI_GL_FBO_RGBA16_PASS")
    if not all(len(x)==1 for x in (prior,start,end,final)) or not prior[0]<start[0]<end[0]<final[0]:return False
    return not any("Having to cleanup texture" in l or "Unable to release texture" in l for l in rows[start[0]:end[0]+1])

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
    edge.self_test();bundle.self_test();manager.self_test();gui_manager.self_test();gui_control.self_test()
    sample=[legacy.TEXTURE_PASS,edge.CPU]+[f"KODI_TEXTURE_EDGE_PIXEL xy={x},{y} got="+",".join(map(str,c)) for x,y,c in edge.SAMPLES]+[edge.FINAL,"KODI_GUI_BATCH_PHASE"]
    def fmt(rows):return "\n".join("[OSConsole] "+row for row in rows)
    assert verify_edge(fmt(sample))
    assert not verify_edge(fmt(sample[1:]))
    assert not verify_edge(fmt(sample[:-1]))
    assert not verify_edge(fmt(sample[1:-1]+[sample[0],sample[-1]]))
    assert not verify_edge(fmt([sample[0],sample[-1]]+sample[1:-1]))
    # Esercita anche ordine completo e diagnostica reale attesa (solo classificatore).
    xbt=[manager.START,"KODI_UNPACK_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures"]+manager.prior.reader.markers()+manager.prior.markers()+["ERROR <general>: "+e for e in manager.prior.ERRORS]+["KODI_UNPACK_GATE_PASS rc=0 (lettore e LZO, non GUI completa)"]+manager.markers()+[manager.FINAL]
    local=[]
    for kind,ref in bundle.expected():
        if kind=="exact":local.append(ref)
        else:
            p,x,y,c=ref
            local.append(f"KODI_LOCAL_BUNDLE_PIXEL phase={p} xy={x},{y} got="+",".join(map(str,c)))
    local=local[:-2]+["ERROR <general>: "+e for e in ERRORS]+local[-2:]
    full=["KODI_GUI_RENDER_PASS fixture"]+xbt+local+["KODI_GL_FBO_RGBA16_PASS"]
    assert verify_bundle(fmt(full))
    native=[row.replace("ERROR <general>: ","error <general>: ",1) if row.startswith("ERROR <general>: ") else row for row in full]
    assert verify_bundle(fmt(native))
    wrong=list(native);i=next(i for i,row in enumerate(wrong) if row.startswith("error <general>: Error loading texture:"));wrong[i]=wrong[i].replace("error <general>","warning <general>",1);assert not verify_bundle(fmt(wrong))
    assert not verify_bundle(fmt(full[1:]))
    assert not verify_bundle(fmt(full[:-1]))
    wrong=list(full);wrong.remove("ERROR <general>: "+ERRORS[0]);assert not verify_bundle(fmt(wrong))
    gui=[]
    for kind,ref in gui_manager.expected():
        if kind=="exact":gui.append(ref)
        else:
            p,x,y,c=ref
            gui.append(f"KODI_GUI_MANAGER_PIXEL phase={p} xy={x},{y} got="+",".join(map(str,c)))
    gui_full=["KODI_LOCAL_BUNDLE_PASS"]+gui+["KODI_GL_FBO_RGBA16_PASS"]
    assert verify_gui_manager(fmt(gui_full))
    assert not verify_gui_manager(fmt(gui_full[1:]))
    assert not verify_gui_manager(fmt(gui_full[:-1]))
    assert not verify_gui_manager(fmt(gui_full[:-2]+["WARNING <general>: Having to cleanup texture fixture"]+gui_full[-2:]))
    control=[]
    for kind,ref in gui_control.expected():
        if kind=="exact":control.append(ref)
        elif kind=="hidden":control.append("KODI_GUI_CONTROL_HIDDEN kind="+ref+" begin=0 draw=0 end=0 got=26,51,77,102")
        else:
            p,x,y,c=ref
            control.append(f"KODI_GUI_CONTROL_PIXEL phase={p} xy={x},{y} got="+",".join(map(str,c)))
    control_full=["KODI_GUI_MANAGER_PASS"]+control+["KODI_GL_FBO_RGBA16_PASS"]
    assert verify_gui_control(fmt(control_full))
    assert not verify_gui_control(fmt(control_full[1:]))
    assert not verify_gui_control(fmt(control_full[:-1]))
    assert not verify_gui_control(fmt(control_full[:-2]+["WARNING <general>: Unable to release texture fixture"]+control_full[-2:]))
    image_ui.self_test()
    image_rows=["KODI_IMAGE_UI_NATIVE_POLL count=1 error=0 touched=0 calibration_called=0 valid=0 xy=0,0 physical=NOT_VERIFIED" if x=="POLL" else "KODI_IMAGE_UI_PIXEL phase=%s xy=%d,%d got=%d,%d,%d,%d"%(x[0],x[1],x[2],*x[3]) if isinstance(x,tuple) else x for x in image_ui.EXPECTED]
    full=["KODI_GUI_CONTROL_PASS"]+image_rows+["KODI_GL_FBO_RGBA16_PASS"]
    assert verify_image_ui(fmt(full)) and not verify_image_ui(fmt(full[1:])) and not verify_image_ui(fmt(full[:-1]))
    assert not verify_image_ui(fmt(full[:-2]+["WARNING <general>: Having to cleanup texture fixture"]+full[-2:]))
    print("KODI_GL_IMAGE_UI_ORACLE_PREVIOUS_AND_NEW_SELF_TEST_PASS")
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
        verify_content(Path(temp)/"content",a.artifact/"local-bundle/fixtures.sha256")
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
    bundle_ok=verify_bundle(log)
    manager_ok=verify_gui_manager(log)
    control_ok=verify_gui_control(log)
    image_ok=verify_image_ui(log)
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
    if bundle_ok:result.update(original_xbt_reader_checks=28,original_lzo_unpack_checks=16,original_xbt_manager_checks=22,local_bundle_checks=34,local_bundle_pixel_checks=32,local_lzo_bgra_verified=True,local_animation_two_frames_verified=True,local_bundle_close_reopen_verified=True)
    if manager_ok:result.update(original_gui_manager_checks=34,original_gui_manager_pixel_checks=24,original_gui_manager_cache_reuse_verified=True,
        original_gui_manager_shared_owner_verified=True,original_gui_manager_unused_release_verified=True,
        original_gui_manager_hw_queue_verified=True,original_texturebundle_wrapper_verified=True)
    if control_ok:result.update(original_gui_control_checks=29,original_gui_control_pixel_checks=48,original_gui_control_hidden_checks=3,original_gui_control_finite_timing_verified=True,original_gui_control_dynamic_reuse_verified=True,original_gui_control_diffuse_verified=True,original_gui_control_unsupported_large_fail_closed=True)
    if image_ok:result.update(original_gui_image_ui_checks=23,original_gui_image_ui_pixel_checks=31,original_image_fallback_verified=True,original_image_visibility_resource_verified=True,original_control_navigation_verified=True,synthetic_touch_to_action_handoff_verified=True,actual_vpad_poll_verified=True,physical_gamepad_touch_verified=False,local_video_playback_verified=False)
    result.update(image_ui_verified=image_ok,gui_control_verified=control_ok,gui_manager_verified=manager_ok,local_bundle_verified=bundle_ok,distinct_row_edge_padding_verified=edge_ok,compressed_texture_verified=False,
        mipmap_verified=False,gui_texture_complete_class_verified=False,guest_program_exception_callback_verified=False)
    passed=result["status"]=="GUEST_CORE_PASS" and mode_ok and title_ok and clip_ok and shader_ok and real_ok and texture_ok and edge_ok and batch_ok and render_ok and bundle_ok and manager_ok and control_ok and image_ok and trap_ok and host_ok
    outcome={"release":"v2.6-experimental-trap+clear","cemu_sha256":PATCHED_BINARY_SHA,
             "manifest_sha256":PATCHED_MANIFEST_SHA,"patched_reference_run":PATCHED_REFERENCE_RUN,
             "source":SOURCE,"rpx_sha256":RPX_SHA,"native_run":NATIVE_RUN,"native_artifact":NATIVE_ARTIFACT,
             "native_zip_sha256":NATIVE_ZIP,"native_and_provider_external_provenance_verified":True,
             "runtime_only_deps_verified":True,"attempts":[result],"gui_render_and_edge_patched_interpreter_pass":passed,"gui_local_bundle_patched_interpreter_pass":passed,"gui_manager_patched_interpreter_pass":passed,"gui_control_patched_interpreter_pass":passed,"gui_image_ui_patched_interpreter_pass":passed,
             "physical_display_verified":False}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if passed else 1)

if __name__=="__main__":main()
