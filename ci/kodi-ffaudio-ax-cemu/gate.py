#!/usr/bin/env python3
"""Immutable FFmpeg6 to AX finite audio guest, no physical audio or AV sync proof."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={CI/"cemu-verified-runtime/launcher.py":"377ce16919dbc5c7e5fe3faf7d8e4f359574fc42",
      CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
      CI.parent/"kodi-ffaudio-ax-gate/verify_guest.py":"1d951dba0217a0b8df24108d68fe142a96946f28"}
for path,want in PINS.items():
    raw=path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:raise ValueError("Oracolo modificato "+str(path))
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
spec=importlib.util.spec_from_file_location("ffaudio_oracle",CI.parent/"kodi-ffaudio-ax-gate/verify_guest.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
SOURCE="5215327b40608ec70bccb63c9dd874467321e356"
BUILD_RUN=53141241776
ARTIFACT_ID=18402201633
ZIP_SHA="005b5787e73118ae20fe668be05e578d8fcca247c5d5aeaf6532a23b78268435"
RPX_SHA="9eb29f7e9526494851cd6b0cc05ecf371796db3e7c5de74cd806456b0299e175"
RPX_SIZE=1031681
PROVIDER_RUN=52970184854
PROVIDER_SOURCE="65b843537e458d2c490b1358cc0a4e088ce6e811"
PROVIDER_ARTIFACT=18332008992
PROVIDER_ZIP="6b74474614d3ebbb1a0b856f717fefca0108df96f40dee864b1e4ace0a91cae3"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
HASHES={
  "COPYING.LGPLv2.1": "b634ab5640e258563c536e658cad87080553df6f34f62269a21d554844e58bfe",
  "SHA256SUMS": "17785f11ac9d04540c57ac2d9724de5e254ae7d80485d9e19f6201d391b82e3b",
  "build.log": "dadf115f08ed4ea649fe03a8b8035f209e6233fa4a61f5fafb8e26ffef460dda",
  "config.h": "c126b92ece97412c2ab4e1ed5ebf2be1098bd4a3054cb769771fcc5a2e799712",
  "config_components.h": "e4fcfd30a027e014bc45d32b5d1256cf9cb2ba992fcd860e5109f2d5ba56025a",
  "elf-nm.txt": "7c5f77e4f1727b6892a3bd1ebd81f0bdc62151edda0edc490b61428a0245ded4",
  "elf-readelf.txt": "89cbc4f9c8f08993215ca45f73a6a9a82f167e3b726e81e52f7386b7811b3d54",
  "ffmpeg-identity.txt": "bb63337325fbe8c2bb75b70ceaa89fb0b6342f9c1c2dabbd9f580196fe4735b3",
  "fixture-proof.txt": "ea3ff8440018de26ba5a32238f9061aa53ffdbd326d9face87f643b67d17b25f",
  "host.log": "81b98396c133ce4444210f35d1fa9dcf96ab1a85f3c62052894fc97b746100ce",
  "installed.sha256": "cb1d38c9f540662e1c0aa8aa57c7c8e6e4398da3f4bfcce09c05739457497377",
  "kodi-wiiu-ffaudio-ax.rpx": "9eb29f7e9526494851cd6b0cc05ecf371796db3e7c5de74cd806456b0299e175",
  "source-commit.txt": "3b5c781cb023e590fc6b270689ca484a63ab3b01d90555bf6313a780c4bb0eda",
  "source-proof.txt": "480107aa5c99e6f01c8ad5a6f1e0f8151c270439ae41a2e11ad9bac7735cd62b",
  "target-archive-headers.txt": "9c7fcabc1bd51d90b76b0bcdf7f1711e5ee1f4d8537055bd1c83702b55ba314e"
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
    p=artifact/"kodi-wiiu-ffaudio-ax.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX non corrispondente")
    if not HASHES or set(HASHES)!={f.name for f in artifact.iterdir()}:raise ValueError("Manifesto nativo incompleto")
    for name,want in HASHES.items():
        f=artifact/name
        if not f.is_file() or f.is_symlink() or sha(f)!=want:raise ValueError("Prova nativa non corrispondente "+name)
    if (artifact/"source-commit.txt").read_text()!=SOURCE+"\n":raise ValueError("Commit prova non corrispondente")
    if (artifact/"SHA256SUMS").read_text().splitlines()!=[RPX_SHA+"  "+p.name]:raise ValueError("Manifesto RPX non corrispondente")
    expected=[f"KODI_FFAX_DECODE codec={codec} rate=48000 frames=15360 errors=0 left={left} right={right}" for codec,(left,right) in oracle.HASHES.items()]+["KODI_FFAX_HOST_PASS"]
    if (artifact/"host.log").read_text().splitlines()!=expected:raise ValueError("Host plane mismatch")
    build=(artifact/"build.log").read_text()
    for x in ("KODI_FFAUDIO_FIXTURE_PASS","KODI_FFAUDIO_ORACLE_SELFTEST_PASS","KODI_FFAUDIO_ORACLE_PASS","KODI_FFAUDIO_FORMAT_PASS","KODI_FFAUDIO_BUILD_PASS","KODI_FFAX_ORACLE_SELFTEST_PASS","KODI_FFAX_HOST_PASS","KODI_FFAX_FORMAT_PASS","KODI_FFAX_BUILD_PASS"):
        if x not in build:raise ValueError("Prova build mancante "+x)
    if not any(x in build for x in ("KODI_FFAUDIO_LIBRARY_BUILD_VALID","KODI_FFAUDIO_LIBRARY_CACHE_VALID")):raise ValueError("Prefix nativo non verificato")
    c=(artifact/"config.h").read_text();cc=(artifact/"config_components.h").read_text()
    for x in ("HAVE_BIGENDIAN 1","ARCH_PPC 0","HAVE_ALTIVEC 0","HAVE_VSX 0","CONFIG_NETWORK 0","CONFIG_SWRESAMPLE 0"):
        if "#define "+x not in c.splitlines():raise ValueError("Native config mismatch "+x)
    for x in ("CONFIG_AAC_DECODER 1","CONFIG_PCM_S16LE_DECODER 1","CONFIG_PCM_S16BE_DECODER 1","CONFIG_MOV_DEMUXER 1"):
        if "#define "+x not in cc.splitlines():raise ValueError("Native decoder config mismatch "+x)
    if re.search(r"^#define CONFIG_[A-Z0-9_]+_PROTOCOL 1$",cc,re.M):raise ValueError("Unexpected protocol")
    nm=(artifact/"elf-nm.txt").read_text()
    for x in ("avformat_open_input","av_read_frame","avformat_close_input","avcodec_find_decoder","avcodec_send_packet","avcodec_receive_frame","avcodec_free_context","av_frame_free","av_packet_free","avio_alloc_context","avio_context_free","av_channel_layout_compare","AXAcquireVoice","AXGetVoiceOffsets","AXInitWithParams","AXSetVoiceSrcType","AXRegisterAppFrameCallback","AXQuit","DCFlushRange"):
        if not re.search(r"\sT "+re.escape(x)+r"$",nm,re.M):raise ValueError("Simbolo nativo assente "+x)
    return p
def verify_deps(proof):
    if (proof.get("runtime_only"),proof.get("provider_binary_sha256"),proof.get("provider_manifest_sha256"),proof.get("ubuntu_contents_index_sha256"))!=(True,PACKAGE_SHA,PACKAGE_MANIFEST,INDEX_SHA):raise ValueError("Runtime non corrispondente")
    rows=proof.get("actual_direct_sonames",{})
    if set(rows)!=set(SONAMES):raise ValueError("SONAME inattesi")
    for name,p in rows.items():
        if p.get("package")!=SONAMES[name] or p.get("architecture")!="amd64" or not p.get("version") or not p.get("loaded_path"):raise ValueError("Pacchetto reale non corrispondente "+name)
def classify(log,mode):
    try:oracle.verify(log)
    except ValueError:return False
    rows=log.splitlines()
    title=[i for i,l in enumerate(rows) if re.search(r"Generated placeholder TitleId: [0-9a-f]{16}$",l)]
    marker=[i for i,l in enumerate(rows) if "KODI_FFAX_" in l or "KODI_WIIU_AX_PCM_READY" in l]
    if len(title)!=1 or len(marker)!=21 or title[0]>=marker[0] or any("[OSConsole]" not in rows[i] for i in marker) or not launcher.mode_verified(log,mode,lambda l:"KODI_FFAX_DECODE " in l and "codec=pcm_le" in l and "frames=15360" in l and l==rows[marker[0]]) or "CEMU_PPC_TRAP_TAKEN" in log:return False
    return True

def done(log):
    return any(s in log for s in ("[OSConsole] KODI_FFAX_PASS","[OSConsole] KODI_FFAX_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log

def self_test():
    oracle.selftest()
    rows=[]
    for codec,abort in oracle.SESSIONS:
        left,right=oracle.HASHES[codec]
        rows += [f"KODI_FFAX_DECODE codec={codec} rate=48000 frames=15360 errors=0 left={left} right={right}",f"KODI_WIIU_AX_PCM_READY rate=48000 quantum=144 frames=15360 voices=2 src=none tv=1 drc=1 loop=0 left={left} right={right}",f"KODI_FFAX_PROGRESS codec={codec} consumed=144 left=144 right=144 clock=3000 delay=15216 callbacks=2", f"KODI_FFAX_ABORT codec={codec} stopped=1 poll_error=1" if abort else f"KODI_FFAX_DRAIN codec={codec} consumed=15360 left=15359 right=15359 clock=320000 delay=0 updates=100",f"KODI_FFAX_CLOSE codec={codec} closed=1 interrupt={int(abort)}"]
    rows += ["KODI_FFAX_PASS rc=0 native=1 (not physical audio or AV sync proof)"]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        guest=[f"[{i:03d}] [OSConsole] "+row for i,row in enumerate(rows)]
        log=["Generated placeholder TitleId: ffffffff12345678",cpu]+guest+["The title terminated the process by calling coreinit.exit(0)"]
        def test(ls):return classify("\n".join(ls),mode)
        assert test(log)
        assert not test(log[1:]) and not test(log[:1]+log[2:])
        assert not test(log[:-1]) and not test(log+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(log[:-1]+[log[-1].replace("(0)","(1)")])
        assert not test(log[:2]+[log[2].replace("[OSConsole]","")]+log[3:])
    print("KODI_FFAX_CEMU_CLASSIFIER_SELF_TEST_PASS")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for n in ("package","artifact","output","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):parser.add_argument("--"+n,type=Path)
    parser.add_argument("--mode",choices=("jit","interp"))
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof,a.mode)):parser.error("specificare input immutabili")
    verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),BUILD_RUN,SOURCE,ARTIFACT_ID,"wiiu-ffaudio-ax-gate",ZIP_SHA)
    verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_SOURCE,PROVIDER_ARTIFACT,"cemu-trap-experiment-package",PROVIDER_ZIP)
    if launcher.verify_patched_package(a.package)!=(PACKAGE_SHA,PACKAGE_MANIFEST):raise ValueError("Provider non corrispondente")
    verify_deps(json.loads(a.deps_proof.read_text()))
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    runtime=launcher.run_guest(a.package,rpx,a.output,a.mode,180,done)
    log=runtime.pop("log")
    proof=classify(log,a.mode)
    good=bool(proof and runtime["cemu_sha256"]==PACKAGE_SHA and runtime["manifest_sha256"]==PACKAGE_MANIFEST and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0))
    result=dict(source=SOURCE,native_run=BUILD_RUN,native_artifact=ARTIFACT_ID,native_zip_sha256=ZIP_SHA,rpx_sha256=RPX_SHA,mode=a.mode,runtime=runtime,ffmpeg_to_ax_finite_guest_pass=good,physical_audio_verified=False,av_sync_verified=False,kodi_ae_verified=False,runtime_only_deps_verified=True,native_and_provider_external_provenance_verified=True)
    if good:result.update(rate=48000,channels=2,frames_per_decoder=15360,samples_compared_per_decoder=30720,abort_and_reopen=True,natural_drains=3,guest_exit=0)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
