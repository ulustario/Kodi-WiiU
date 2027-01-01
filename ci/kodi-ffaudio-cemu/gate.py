#!/usr/bin/env python3
"""Immutable FFmpeg6 audio guest, actual decode only, no physical audio or AV sync proof."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={CI/"cemu-verified-runtime/launcher.py":"377ce16919dbc5c7e5fe3faf7d8e4f359574fc42",
      CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
      CI.parent/"kodi-ffaudio-gate/verify_guest.py":"e6cce9ad33a5645c10ff21ee5926fd680cb6418d"}
for path,want in PINS.items():
    raw=path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:raise ValueError("Oracolo modificato "+str(path))
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
spec=importlib.util.spec_from_file_location("ffaudio_oracle",CI.parent/"kodi-ffaudio-gate/verify_guest.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
SOURCE="cbb995044cca83bd37ffa7351b90b14c4045b1e1"
BUILD_RUN=53140079201
ARTIFACT_ID=18401557583
ZIP_SHA="4294e26afc4be961fd0afbfe3f1ffe71f4de4f7f06152a8cee83464da03eefbb"
RPX_SHA="4a8fa22e492ca466417ca3d8cb57ce70a143ce86a941ba3bc35c91f21ccae7e1"
RPX_SIZE=1029738
PROVIDER_RUN=52970184854
PROVIDER_SOURCE="65b843537e458d2c490b1358cc0a4e088ce6e811"
PROVIDER_ARTIFACT=18332008992
PROVIDER_ZIP="6b74474614d3ebbb1a0b856f717fefca0108df96f40dee864b1e4ace0a91cae3"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
HASHES={
  "COPYING.LGPLv2.1": "b634ab5640e258563c536e658cad87080553df6f34f62269a21d554844e58bfe",
  "SHA256SUMS": "84680414e2cedfc34f74fdc46e10455d7b11f2ad01d640fc57ffef7edb64705e",
  "build.log": "d1eaff389005b11ca9dadb6155a246e9d6d40ad38eb32c22c04334cfae01c28c",
  "config.h": "c126b92ece97412c2ab4e1ed5ebf2be1098bd4a3054cb769771fcc5a2e799712",
  "config_components.h": "e4fcfd30a027e014bc45d32b5d1256cf9cb2ba992fcd860e5109f2d5ba56025a",
  "elf-nm.txt": "ecba27d2670fd899834c6d2b9a671148b0b73c0ae5a36424d5c33b278146ee12",
  "elf-readelf.txt": "344ac4566c7c2a7831aabada6b6b6a9c5201b66110e275cbc432596f3d38747d",
  "ffaudio.map": "2f58fadc1f425e1b28f6f49ffe9006d15f912d92a6debaa9a66926768c0fd895",
  "ffmpeg-identity.txt": "bb63337325fbe8c2bb75b70ceaa89fb0b6342f9c1c2dabbd9f580196fe4735b3",
  "fixture-proof.txt": "ea3ff8440018de26ba5a32238f9061aa53ffdbd326d9face87f643b67d17b25f",
  "host-compile.log": "c09eb23309644e18ddb746ccdfce23721b6265c90299099ef96094ce8891c467",
  "host-config.log": "8e8f7cc5a05ca38942e4842f0fa1c4deb8d83a162936aaee80eb4c0b2f3717b8",
  "host-configure.log": "099bf0cbff2afe5f5f09f1310ad318d3ab95a4f9b2808c5a79b03e5212eeb161",
  "host.log": "5c3e8d74d7377477045592cd0af1862976fd0ad2e8bf7c704584518d8ac69893",
  "installed.sha256": "cb1d38c9f540662e1c0aa8aa57c7c8e6e4398da3f4bfcce09c05739457497377",
  "kodi-wiiu-ffaudio.rpx": "4a8fa22e492ca466417ca3d8cb57ce70a143ce86a941ba3bc35c91f21ccae7e1",
  "source-commit.txt": "f9d165aa4624ebc5575d36f572cacf83b898c112fe50662b2d99c855ec6af128",
  "source-proof.txt": "f2f24c9d3dc99f413d37d2a6ca9ed8a6801cb36fbcf09778afd0c7eb4c12b8cb",
  "target-archive-headers.txt": "9c7fcabc1bd51d90b76b0bcdf7f1711e5ee1f4d8537055bd1c83702b55ba314e",
  "target-compile.log": "5006c4dd4ae1489cfc7552503641965fc17db31b0b869256a75b3e450ff17ed8",
  "target-config.log": "e9e7879122421b8c97b2a88e5336e14a1b2a0d736a4d49c8c43ce3a0cb67c451",
  "target-configure.log": "14e5a81e23510f4fca3fecb659a753c2b006d3cbd85f8d0e1614305ffb799eac",
  "target-install.log": "caf9c1bdbcaf8c93cce80f8df89e219b6b8b7d326db0cc25dad9ba0ba96045f4"
}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify_run(run,artifacts,run_id,source,artifact_id,name,zip_sha):
    if (run.get("id"),run.get("head_sha"),run.get("conclusion"))!=(run_id,source,"success"):
        raise ValueError("Run esterna non corrispondente")
    found=[a for a in artifacts.get("artifacts",[]) if a.get("id")==artifact_id]
    if len(found)!=1:raise ValueError("Artefatto non univoco")
    a=found[0]
    if (a.get("name"),a.get("digest"),a.get("expired"))!=(name,"sha256:"+zip_sha,False):raise ValueError("Artefatto non corrispondente")
    if (a.get("workflow_run") or {}).get("id")!=run_id or (a.get("workflow_run") or {}).get("head_sha")!=source:raise ValueError("Provenienza artefatto incoerente")
def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-ffaudio.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX non corrispondente")
    if not HASHES or set(HASHES)!={f.name for f in artifact.iterdir()}:raise ValueError("Manifesto nativo incompleto")
    for name,want in HASHES.items():
        f=artifact/name
        if not f.is_file() or f.is_symlink() or sha(f)!=want:raise ValueError("Prova nativa non corrispondente "+name)
    if (artifact/"source-commit.txt").read_text()!=SOURCE+"\n":raise ValueError("Commit prova non corrispondente")
    if (artifact/"SHA256SUMS").read_text().splitlines()!=[RPX_SHA+"  "+p.name]:raise ValueError("Manifesto RPX non corrispondente")
    oracle.verify((artifact/"host.log").read_text(),False)
    build=(artifact/"build.log").read_text()
    for x in ("KODI_FFAUDIO_FIXTURE_PASS","KODI_FFAUDIO_ORACLE_SELFTEST_PASS","KODI_FFAUDIO_ORACLE_PASS","KODI_FFAUDIO_FORMAT_PASS","KODI_FFAUDIO_BUILD_PASS"):
        if x not in build:raise ValueError("Prova build mancante "+x)
    if not any(x in build for x in ("KODI_FFAUDIO_LIBRARY_BUILD_VALID","KODI_FFAUDIO_LIBRARY_CACHE_VALID")):raise ValueError("Prefix nativo non verificato")
    c=(artifact/"config.h").read_text();cc=(artifact/"config_components.h").read_text()
    for x in ("HAVE_BIGENDIAN 1","ARCH_PPC 0","HAVE_ALTIVEC 0","HAVE_VSX 0","CONFIG_NETWORK 0","CONFIG_SWRESAMPLE 0"):
        if "#define "+x not in c.splitlines():raise ValueError("Native config mismatch "+x)
    for x in ("CONFIG_AAC_DECODER 1","CONFIG_PCM_S16LE_DECODER 1","CONFIG_PCM_S16BE_DECODER 1","CONFIG_MOV_DEMUXER 1"):
        if "#define "+x not in cc.splitlines():raise ValueError("Native decoder config mismatch "+x)
    if re.search(r"^#define CONFIG_[A-Z0-9_]+_PROTOCOL 1$",cc,re.M):raise ValueError("Unexpected protocol")
    nm=(artifact/"elf-nm.txt").read_text()
    for x in ("avformat_open_input","av_read_frame","avformat_close_input","avcodec_find_decoder","avcodec_send_packet","avcodec_receive_frame","avcodec_free_context","av_frame_free","av_packet_free","avio_alloc_context","avio_context_free","av_channel_layout_compare"):
        if not re.search(r"\sT "+re.escape(x)+r"$",nm,re.M):raise ValueError("Simbolo nativo assente "+x)
    return p
def verify_deps(proof):
    if (proof.get("runtime_only"),proof.get("provider_binary_sha256"),proof.get("provider_manifest_sha256"),proof.get("ubuntu_contents_index_sha256"))!=(True,PACKAGE_SHA,PACKAGE_MANIFEST,INDEX_SHA):raise ValueError("Runtime non corrispondente")
    rows=proof.get("actual_direct_sonames",{})
    if set(rows)!=set(SONAMES):raise ValueError("SONAME inattesi")
    for name,p in rows.items():
        if p.get("package")!=SONAMES[name] or p.get("architecture")!="amd64" or not p.get("version") or not p.get("loaded_path"):raise ValueError("Pacchetto reale non corrispondente "+name)
def classify(log,mode):
    try:
        proof=oracle.verify(log,True)
    except ValueError:return None
    rows=log.splitlines()
    title=[i for i,l in enumerate(rows) if re.search(r"Generated placeholder TitleId: [0-9a-f]{16}$",l)]
    start=[i for i,l in enumerate(rows) if "[OSConsole] KODI_FFAUDIO_START " in l]
    if (len(title)!=1 or len(start)!=1 or title[0]>=start[0] or
        not launcher.mode_verified(log,mode,lambda l:"KODI_FFAUDIO_START " in l) or
        "CEMU_PPC_TRAP_TAKEN" in log):return None
    return proof
def done(log):
    return any(s in log for s in ("[OSConsole] KODI_FFAUDIO_PASS","[OSConsole] KODI_FFAUDIO_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
def self_test():
    oracle.selftest()
    a=oracle.PREFIX+"DECODE codec=aac rate=48000 channels=2 frames=15360 packets=16 blocks=15 first=0 end=15360 owned=1 errors=0 max_error=0 different=0 peak=918,1752 pos=4800,12000 nonzero=242,361"
    p=oracle.PREFIX+"DECODE codec=pcm_le rate=48000 channels=2 frames=15360 packets=15 blocks=15 first=0 end=15360 owned=1 errors=0 max_error=0 different=0 peak=1234,2345 pos=4800,12000 nonzero=1,1"
    markers=[oracle.START,a,p,p.replace("pcm_le","pcm_be"),oracle.NEG,oracle.terminal(True)]
    guest=["[OSConsole] "+row for row in markers]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        rows=["Generated placeholder TitleId: ffffffff12345678",cpu]+guest+[oracle.EXIT]
        def test(ls):return classify("\n".join(ls),mode)
        assert len(test(rows))==3
        assert not test(rows[1:]) and not test(rows[:1]+rows[2:])
        assert not test(rows[:-1]) and not test(rows+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(rows[:-1]+[oracle.EXIT.replace("(0)","(1)")])
        assert not test(rows[:2]+[rows[-1]]+rows[2:-1])
    print("KODI_FFAUDIO_CEMU_CLASSIFIER_SELF_TEST_PASS")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for n in ("package","artifact","output","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):parser.add_argument("--"+n,type=Path)
    parser.add_argument("--mode",choices=("jit","interp"))
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof,a.mode)):parser.error("specificare input immutabili")
    verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),BUILD_RUN,SOURCE,ARTIFACT_ID,"wiiu-ffaudio-gate",ZIP_SHA)
    verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_SOURCE,PROVIDER_ARTIFACT,"cemu-trap-experiment-package",PROVIDER_ZIP)
    if launcher.verify_patched_package(a.package)!=(PACKAGE_SHA,PACKAGE_MANIFEST):raise ValueError("Provider non corrispondente")
    verify_deps(json.loads(a.deps_proof.read_text()))
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    runtime=launcher.run_guest(a.package,rpx,a.output,a.mode,180,done)
    log=runtime.pop("log")
    proof=classify(log,a.mode)
    good=bool(proof and runtime["cemu_sha256"]==PACKAGE_SHA and runtime["manifest_sha256"]==PACKAGE_MANIFEST and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0))
    result=dict(source=SOURCE,native_run=BUILD_RUN,native_artifact=ARTIFACT_ID,native_zip_sha256=ZIP_SHA,rpx_sha256=RPX_SHA,mode=a.mode,runtime=runtime,ffmpeg_aac_pcm_guest_pass=good,physical_audio_verified=False,av_sync_verified=False,kodi_ae_verified=False,runtime_only_deps_verified=True,native_and_provider_external_provenance_verified=True)
    if good:result.update(rate=48000,channels=2,frames_per_decoder=15360,samples_compared_per_decoder=30720,codec_results=proof,negative_categories=6,guest_exit=0)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
