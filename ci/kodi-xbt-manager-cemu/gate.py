#!/usr/bin/env python3
"""Gate XbtManager locale e prior XBT/LZO su Cemu verificato immutabile."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
from launcher import verify_patched_package,run_guest,mode_verified
from install_runtime_deps import SONAMES,INDEX_SHA
spec=importlib.util.spec_from_file_location("xbt_oracle",CI.parent/"kodi-xbt-manager-gate/tests/oracle.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
BUILD_RUN=52986383026
ARTIFACT_ID=18337808445
SOURCE="143afa1e68d779a1a7e15b06d4dfab6170351e61"
RPX_SHA="43dd308c07dfff36914471550f95c1074de38fdb57c27005b287f9e07ce371c8"
RPX_SIZE=659234
TITLE="ffffffff68e85025"
ZIP_SHA="77caf762e9ac6519a236f2826322bb87db4f482067ff55bbf3e678826f01900a"
KODI_SOURCE="a3a448d26b8d560a65655dab2cd122994dc4e146"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify_run(run,artifact):
    if (run.get("id"),run.get("head_sha"),run.get("conclusion"))!=(BUILD_RUN,SOURCE,"success"):
        raise ValueError("Provenienza run XBT esterna non corrispondente")
    if (artifact.get("id"),artifact.get("name"),artifact.get("digest"),artifact.get("expired"))!=(
        ARTIFACT_ID,"wiiu-kodi-xbt-manager-gate","sha256:"+ZIP_SHA,False):
        raise ValueError("Artefatto XBT non corrispondente al pin")
    proof=artifact.get("workflow_run") or {}
    if proof.get("id")!=BUILD_RUN or proof.get("head_sha")!=SOURCE:
        raise ValueError("Head artefatto XBT non corrispondente")
def verify_content(content,manifest):
    expected={}
    for line in manifest.read_text().splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  ([a-z0-9-]+\.xbt)",line)
        if not m or m[2] in expected:raise ValueError("Manifesto XBT sintetico non valido")
        expected[m[2]]=m[1]
    if len(expected)!=17 or set(p.name for p in content.iterdir())!=set(expected):
        raise ValueError("Contenuto XBT sintetico inatteso")
    for name,value in expected.items():
        path=content/name
        if not path.is_file() or path.is_symlink() or sha(path)!=value:raise ValueError("Fixture XBT alterata")
def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-xbt-manager-gate.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:
        raise ValueError("RPX nativo XBT non corrispondente")
    if (artifact/"SHA256SUMS").read_text()!=RPX_SHA+"  "+p.name+"\n":
        raise ValueError("Manifesto RPX non corrispondente")
    for name,want in (("original-xbt.sha256","593f06a89f6d363f312eb4523fed33f943d6507cd9da722f3c83a7f180b40aa4"),
                      ("staged-xbt.sha256","53cd96aca2e383c9da7fcba05774244a0ae44306aae4cbe342d0f6aac54830a1"),
                      ("fixtures.sha256","895861d4191dbaa6978253bf7ea15d2983bfaee2853b359e352139c7b9c8f5e9"),
                      ("host.log","88304bb2be4bf75a61038921cd6a6d269ea7dbca2f86f944af50453ae9561564"),
                      ("unpack-source-proof.txt","8d71c38b675255f5b8f338e0a5c7ff11f40a8ad7f52ab8eda9a404884fd0c7db"),
                      ("clog-source-proof.txt","5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a"),
                      ("critical-source-proof.txt","b4c1e55354f74cee9a4e564b9afbaecaa2ffb36cb898f1915eddf64005c5fb2a"),
                      ("manager-source-proof.txt","bfd07ad3798a3d116de5748744e7008e7cb347402ea8459c2fd9d0f0f271ac54"),
                      ("lzo-cache-proof/lzo-archive.sha256","f1de1964ec4d82f40394f25068eff2c4fc23460cce66cb9e5ac9e43700520e38"),
                      ("lzo-cache-proof/lzo-archive-headers.txt","ab6f7ec128188735ebccff0d26093f95ac11f25d0997a9966ff7fb927ec6a070"),
                      ("lzo-cache-proof/lzo-archive-members.txt","bdbba3e0ba9fa1dfe2224f32fe3957a1657a33f9bde68f522fa6feaad063e458"),
                      ("lzo-cache-proof/identity.txt","cfcdd5bd761dd89eee82611371969b3ec0389724e1377bb462b824c776fc57bf"),
                      ("lzo-cache-proof/installed.sha256","38deb75425794b6e6d1df0381dbf9220a9eba6ed9e11c13529db7f1ef123cb02"),
                      ("target-compile-flags.txt","5c1a7145f06818236d7376204adfa2087040ac4764979d2e968ed5fb0fc7655a"),
                      ("linked-symbols.txt","8cd5800f0af5a2506f037c863154edd553634c1b988f5eecef72b3f8e0a04730"),
                      ("log-deps-identity.txt","7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7"),
                      ("installed.sha256","f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48")):
        if sha(artifact/name)!=want:raise ValueError("Manifesto XBT non corrispondente: "+name)
    if (artifact/"source-pins.txt").read_text().splitlines()!=[
        "https://github.com/xbmc/xbmc/tree/"+KODI_SOURCE,
        "https://github.com/ulustario/Kodi-WiiU/tree/"+SOURCE] or (artifact/"source-commit.txt").read_text()!=SOURCE+"\n":
        raise ValueError("Provenienza sorgenti non corrispondente")
    if not oracle.verify((artifact/"host.log").read_text()):
        raise ValueError("Prova host Unpack non corrispondente")
    symbols=(artifact/"linked-symbols.txt").read_text()
    for symbol in ("CXbtManager::GetReader","CXbtManager::Release","CXbtManager::GetFiles","CXbtManager::HasFiles",
                   "CURL::SetFileName","CURL::SetProtocol","CURL::Decode","CURL::Encode","CUrlOptions::AddOptions","CVariant::asString",
                   "OSInitMutex","OSLockMutex","OSUnlockMutex","CTextureBundleXBT::UnpackFrame","CXBTFReader::Open","CXBTFReader::Close","CXBTFReader::Load",
                   "CServiceBroker::CreateLogging()","CServiceBroker::DestroyLogging()","CLog::GetInstance()","CLog::Log<>",
                   "CLog::Log<unsigned long long, unsigned long long>","CLog::FormatLineBreaks","IPlatformLog::CreatePlatformLog()",
                   "WiiUConsoleSink::sink_it_","lzo1x_decompress_safe","__lzo_init_v2","fopen","fread","fseek"):
        if symbol not in symbols:raise ValueError("Simbolo originale mancante "+symbol)
    if "CURL::Parse(" in symbols or "CURL::Get()" in symbols:
        raise ValueError("Chiusura oltre il confine locale")
    manifest=(artifact/"lzo-cache-proof/installed.sha256").read_text().splitlines()
    if len(manifest)!=16 or sum(line.endswith("  ./include/lzo/"+line.split("/")[-1]) for line in manifest)!=13 or not any(
       line=="79bb9af97651b637dca0c1b8ba5d0e1ce0b784d8c43b26500933228cee4d8d91  ./lib/liblzo2.a" for line in manifest):
        raise ValueError("Prefix LZO non minimale o hash inatteso")
    archive=(artifact/"lzo-cache-proof/lzo-archive-headers.txt").read_text()
    for pattern in (r"Class:\s+ELF32",r"Data:\s+[^\n]*big endian",r"Machine:\s+PowerPC",r"Type:\s+REL"):
        if len(re.findall(pattern,archive))!=67:raise ValueError("Architettura archive LZO inattesa")
    verify_content(artifact/"content/xbt-fixtures",artifact/"fixtures.sha256")
    return p
def verify_deps(proof):
    if (proof.get("runtime_only"),proof.get("provider_binary_sha256"),proof.get("provider_manifest_sha256"),
        proof.get("ubuntu_contents_index_sha256"))!=(True,PACKAGE_SHA,PACKAGE_MANIFEST,INDEX_SHA):
        raise ValueError("Provenienza runtime-only non corrispondente")
    rows=proof.get("actual_direct_sonames",{})
    if set(rows)!=set(SONAMES):raise ValueError("SONAME inattesi")
    for name,p in rows.items():
        if p.get("package")!=SONAMES[name] or p.get("architecture")!="amd64" or not p.get("version") or not p.get("loaded_path"):
            raise ValueError("Pacchetto reale non corrispondente "+name)
def classify(log,mode):
    rows=log.splitlines()
    markers=[(i,line.split("[OSConsole] ",1)[1]) for i,line in enumerate(rows) if "[OSConsole] KODI_XBT_MANAGER_" in line]
    success=[i for i,m in markers if m=="KODI_XBT_MANAGER_GATE_PASS rc=0 (bundle locale, non GUI completa)"]
    exits=[i for i,line in enumerate(rows) if "The title terminated the process by calling coreinit.exit(0)" in line]
    return (oracle.verify(log,guest=True) and len(success)==1 and len(exits)==1 and success[0]<exits[0]
      and mode_verified(log,mode,lambda line:"KODI_XBT_MANAGER_START " in line) and "Generated placeholder TitleId: "+TITLE in log
      and "CEMU_PPC_TRAP_TAKEN" not in log and not any("coreinit.exit(1)" in row for row in rows))
def done(log):
    return any(s in log for s in ("KODI_XBT_MANAGER_GATE_PASS","KODI_XBT_MANAGER_GATE_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
def self_test():
    oracle.self_test()
    expected=[oracle.START,"KODI_UNPACK_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures"]+oracle.prior.reader.markers()+oracle.prior.markers()+["ERROR <general>: "+s for s in oracle.prior.ERRORS]+[
        "KODI_UNPACK_GATE_PASS rc=0 (lettore e LZO, non GUI completa)"]+oracle.markers()+[oracle.FINAL]
    guest=["[00] [OSConsole] "+row for row in expected]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        rows=["Generated placeholder TitleId: "+TITLE,cpu]+guest+["The title terminated the process by calling coreinit.exit(0)"]
        def test(ls):return classify("\n".join(ls),mode)
        assert test(rows)
        assert not test(rows[1:]) and not test(rows[:1]+rows[2:])
        assert not test(rows[:-1]) and not test(rows+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(rows[:-1]+["The title terminated the process by calling coreinit.exit(1)"])
        assert not test(rows[:2]+[rows[-1]]+rows[2:-1])
    print("KODI_XBT_MANAGER_CEMU_CLASSIFIER_SELF_TEST_PASS (solo classificatore)")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for n in ("package","artifact","output","run-proof","artifact-proof","deps-proof"):parser.add_argument("--"+n,type=Path)
    parser.add_argument("--mode",choices=("jit","interp"))
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.run_proof,a.artifact_proof,a.deps_proof,a.mode)):parser.error("specificare input e modalita")
    artifact_rows=json.loads(a.artifact_proof.read_text()).get("artifacts",[])
    matches=[row for row in artifact_rows if row.get("id")==ARTIFACT_ID]
    if len(matches)!=1:raise ValueError("Artefatto XBT non univoco nella run")
    verify_run(json.loads(a.run_proof.read_text()),matches[0])
    verify_patched_package(a.package)
    if sha(a.package/"Cemu")!=PACKAGE_SHA or sha(a.package/"SHA256SUMS")!=PACKAGE_MANIFEST:
        raise ValueError("Il provider deve essere il package trap-only gia' verificato")
    verify_deps(json.loads(a.deps_proof.read_text()))
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="kodi-xbt-title-") as temp:
        t=Path(temp);code=t/"code";code.mkdir();target=code/rpx.name
        shutil.copyfile(rpx,target);shutil.copytree(a.artifact/"content",t/"content")
        if sha(target)!=RPX_SHA:raise ValueError("Copia RPX alterata")
        verify_content(t/"content/xbt-fixtures",a.artifact/"fixtures.sha256")
        runtime=run_guest(a.package,target,a.output,a.mode,180,done,capture=False)
    log=runtime.pop("log")
    good=classify(log,a.mode) and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (
        runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0)
    result={"native_run":BUILD_RUN,"native_artifact":ARTIFACT_ID,"source":SOURCE,"rpx_sha256":RPX_SHA,
       "artifact_zip_sha256":ZIP_SHA,"external_run_head_verified":True,
       "source_pins_own_commit_field_verified":True,"original_xbt_blob_manifests_verified":True,
       "real_content_files_verified":17,"mode":a.mode,"runtime":runtime,
       "original_xbt_guest_pass":bool(good),"compressed_lzo_verified":bool(good),"local_manager_verified":bool(good),"gui_render_verified":False,
       "runtime_only_deps_verified":True,"timestamp_reload_host_verified":True,"timestamp_reload_guest_verified":False}
    if good:result.update(reader_checks=28,unpack_checks=16,manager_checks=22,frame_payloads=3,decoded_payloads=3,manager_payloads=3,malformed_rejected=11,real_clog_errors=6,guest_file_io_verified=True)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
