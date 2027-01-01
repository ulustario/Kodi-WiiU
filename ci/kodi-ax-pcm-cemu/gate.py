#!/usr/bin/env python3
"""Gate AX finito: riusa RPX e provider verificati, prova solo offset/stop guest reali."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={CI/"cemu-verified-runtime/launcher.py":"eaade503baaf3d990787906730cbd9106c9706a8",
      CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
      CI.parent/"kodi-ax-pcm-gate/verify_guest.py":"f0b7bbcb4d760070aa0a1f3b77bba18af52586b0"}
for path,want in PINS.items():
    raw=path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:raise ValueError("Oracolo modificato "+str(path))
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
spec=importlib.util.spec_from_file_location("ax_oracle",CI.parent/"kodi-ax-pcm-gate/verify_guest.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
SOURCE="6241296a1283c8e1be8f0d59dbc3566718eb8815"
BUILD_RUN=53137510992
ARTIFACT_ID=18400796782
ZIP_SHA="2a0e7d6f1cd724ee842cbb107698fb7c2319f0558260d2a40b5a0ed753af7bc4"
RPX_SHA="f5aac6fc46238555972b784daa55b17337c616e2e1a82647aaf949d85ff6b602"
RPX_SIZE=87543
PROVIDER_RUN=52970184854
PROVIDER_SOURCE="65b843537e458d2c490b1358cc0a4e088ce6e811"
PROVIDER_ARTIFACT=18332008992
PROVIDER_ZIP="6b74474614d3ebbb1a0b856f717fefca0108df96f40dee864b1e4ace0a91cae3"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
HASHES={
  "SHA256SUMS": "2c49378c078649e73dede33d2d61d7c6505c2893b460d6aa1fcf62cb680540e5",
  "ax-pcm.map": "bdb7994dc857fb7bda7186603c659aa0b87ef1573dafe4fd044ecdae3e4c142f",
  "build.log": "8e66c7d007058c701e44aab5958a3f3f127fd180aaf7075584ce27d297eadea8",
  "elf-nm.txt": "92c5c8e96f462d0649a39d637361b5fb72731bd91a67e787e456a20e6bb2694d",
  "elf-readelf.txt": "be4d059a0404ece76eb73ed502dfd912019a14360d9efc13a8397e56fef25546",
  "host.txt": "9fac5f1b9be34148cbf1f7eb3b4867054f25cf785d4d343fd1be41d0b18fe1cc",
  "kodi-wiiu-ax-pcm.rpx": "f5aac6fc46238555972b784daa55b17337c616e2e1a82647aaf949d85ff6b602",
  "source-toolchain.txt": "32afbb3ead112919af10d2b7adc3aa908fea0969facee5a63f2ec141dab72137"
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
    p=artifact/"kodi-wiiu-ax-pcm.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX non corrispondente")
    if not HASHES or set(HASHES)!={f.name for f in artifact.iterdir()}:raise ValueError("Manifesto nativo incompleto")
    for name,want in HASHES.items():
        f=artifact/name
        if not f.is_file() or f.is_symlink() or sha(f)!=want:raise ValueError("Prova nativa non corrispondente "+name)
    if (artifact/"source-toolchain.txt").read_text().splitlines()[0]!=SOURCE:raise ValueError("Commit prova non corrispondente")
    if (artifact/"SHA256SUMS").read_text().splitlines()!=[RPX_SHA+"  "+p.name]:raise ValueError("Manifesto RPX non corrispondente")
    if "KODI_WIIU_AX_PCM_HOST_PASS" not in (artifact/"host.txt").read_text():raise ValueError("Prova PCM host fallita")
    build=(artifact/"build.log").read_text()
    for x in ("KODI_WIIU_AX_PCM_HOST_PASS","KODI_WIIU_AX_PCM_FORMAT_PASS","KODI_WIIU_AX_PCM_BUILD_PASS"):
        if x not in build:raise ValueError("Prova build mancante "+x)
    nm=(artifact/"elf-nm.txt").read_text()
    for x in ("AXAcquireVoice","AXSetVoiceOffsets","AXGetVoiceOffsets","AXSetVoiceDeviceMix","AXSetVoiceSrcType","AXSetVoiceState","AXIsVoiceRunning","AXFreeVoice","AXQuit","AXRegisterAppFrameCallback","AXDeregisterAppFrameCallback","DCFlushRange"):
        if not re.search(r"\s"+re.escape(x)+r"$",nm,re.M):raise ValueError("Simbolo nativo assente "+x)
    return p
def verify_deps(proof):
    if (proof.get("runtime_only"),proof.get("provider_binary_sha256"),proof.get("provider_manifest_sha256"),proof.get("ubuntu_contents_index_sha256"))!=(True,PACKAGE_SHA,PACKAGE_MANIFEST,INDEX_SHA):raise ValueError("Runtime non corrispondente")
    rows=proof.get("actual_direct_sonames",{})
    if set(rows)!=set(SONAMES):raise ValueError("SONAME inattesi")
    for name,p in rows.items():
        if p.get("package")!=SONAMES[name] or p.get("architecture")!="amd64" or not p.get("version") or not p.get("loaded_path"):raise ValueError("Pacchetto reale non corrispondente "+name)
def classify(log,mode):
    try:
        proof=oracle.verify(log)
    except ValueError:return None
    rows=log.splitlines()
    title=[i for i,l in enumerate(rows) if re.search(r"Generated placeholder TitleId: [0-9a-f]{16}$",l)]
    start=[i for i,l in enumerate(rows) if "[OSConsole] KODI_WIIU_AX_PCM_READY " in l]
    if (len(title)!=1 or len(start)!=1 or title[0]>=start[0] or
        not launcher.mode_verified(log,mode,lambda l:"KODI_WIIU_AX_PCM_READY " in l) or
        "CEMU_PPC_TRAP_TAKEN" in log):return None
    return proof
def done(log):
    return any(s in log for s in ("[OSConsole] KODI_WIIU_AX_PCM_PASS","[OSConsole] KODI_WIIU_AX_PCM_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
def self_test():
    oracle.selftest()
    markers=[
      oracle.PREFIX+"READY rate=48000 quantum=144 frames=48000 voices=2 src=none tv=1 drc=1 loop=0 left=3aa3a69b right=c9fd11aa",
      oracle.PREFIX+"PROGRESS consumed=144 left=144 right=144 callbacks=4 clock_us=3000 delay=47856",
      oracle.PREFIX+"DRAIN frames=48000 consumed=48000 left=47999 right=47999 callbacks=337 updates=100 clock_us=1000000 delay=0",oracle.CLEAN,oracle.PASS]
    guest=["[OSConsole] "+row for row in markers]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        rows=["Generated placeholder TitleId: ffffffff12345678",cpu]+guest+[oracle.EXIT]
        def test(ls):return classify("\n".join(ls),mode)
        assert test(rows)==(144,144,337,100)
        assert not test(rows[1:]) and not test(rows[:1]+rows[2:])
        assert not test(rows[:-1]) and not test(rows+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(rows[:-1]+[oracle.EXIT.replace("(0)","(1)")])
        assert not test(rows[:2]+[rows[-1]]+rows[2:-1])
    print("KODI_AX_PCM_CEMU_CLASSIFIER_SELF_TEST_PASS")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for n in ("package","artifact","output","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):parser.add_argument("--"+n,type=Path)
    parser.add_argument("--mode",choices=("jit","interp"))
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof,a.mode)):parser.error("specificare input immutabili")
    verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),BUILD_RUN,SOURCE,ARTIFACT_ID,"wiiu-kodi-ax-pcm-gate",ZIP_SHA)
    verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_SOURCE,PROVIDER_ARTIFACT,"cemu-trap-experiment-package",PROVIDER_ZIP)
    if launcher.verify_patched_package(a.package)!=(PACKAGE_SHA,PACKAGE_MANIFEST):raise ValueError("Provider non corrispondente")
    verify_deps(json.loads(a.deps_proof.read_text()))
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    runtime=launcher.run_guest(a.package,rpx,a.output,a.mode,180,done)
    log=runtime.pop("log")
    proof=classify(log,a.mode)
    good=bool(proof and runtime["cemu_sha256"]==PACKAGE_SHA and runtime["manifest_sha256"]==PACKAGE_MANIFEST and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0))
    result=dict(source=SOURCE,native_run=BUILD_RUN,native_artifact=ARTIFACT_ID,native_zip_sha256=ZIP_SHA,rpx_sha256=RPX_SHA,mode=a.mode,runtime=runtime,ax_pcm_guest_pass=good,physical_audio_verified=False,av_sync_verified=False,kodi_ae_verified=False,runtime_only_deps_verified=True,native_and_provider_external_provenance_verified=True)
    if good:
        quantum,consumed,callbacks,updates=proof
        result.update(native_rate=48000,quantum=quantum,first_observed_offset=consumed,callbacks=callbacks,offset_updates=updates,natural_drained_samples=48000,clock_us=1000000,guest_exit=0)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
