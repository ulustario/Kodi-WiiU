#!/usr/bin/env python3
"""Gate XBT UnpackFrame e LZO su Cemu trap-only verificato; file immutabili."""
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
spec=importlib.util.spec_from_file_location("xbt_oracle",CI.parent/"kodi-xbt-unpack-gate/tests/oracle.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
BUILD_RUN=52982481326
ARTIFACT_ID=18336468178
SOURCE="c358f27d22abc9131f118747de08245359fae8a7"
RPX_SHA="c7e2f90d8e8b4d8c6b824ff705b1a2c3820fe6ccfd7b6290c3b9d80ce2045705"
RPX_SIZE=617280
TITLE="ffffffff20acead5"
ZIP_SHA="49f00450af3936948244cbbddec983c11dfd706fa4ec235a8e34abae40a07a7e"
KODI_SOURCE="a3a448d26b8d560a65655dab2cd122994dc4e146"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify_run(run,artifact):
    if (run.get("id"),run.get("head_sha"),run.get("conclusion"))!=(BUILD_RUN,SOURCE,"success"):
        raise ValueError("Provenienza run XBT esterna non corrispondente")
    if (artifact.get("id"),artifact.get("name"),artifact.get("digest"),artifact.get("expired"))!=(
        ARTIFACT_ID,"wiiu-kodi-xbt-unpack-gate","sha256:"+ZIP_SHA,False):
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
    p=artifact/"kodi-wiiu-xbt-unpack-gate.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:
        raise ValueError("RPX nativo XBT non corrispondente")
    if (artifact/"SHA256SUMS").read_text()!=RPX_SHA+"  "+p.name+"\n":
        raise ValueError("Manifesto RPX non corrispondente")
    for name,want in (("original-xbt.sha256","593f06a89f6d363f312eb4523fed33f943d6507cd9da722f3c83a7f180b40aa4"),
                      ("staged-xbt.sha256","53cd96aca2e383c9da7fcba05774244a0ae44306aae4cbe342d0f6aac54830a1"),
                      ("fixtures.sha256","895861d4191dbaa6978253bf7ea15d2983bfaee2853b359e352139c7b9c8f5e9"),
                      ("host.log","30f8ec7b417cb2b2cd49653cde7db07ca4131bbc4342c30129d51bb96c4a16c9"),
                      ("unpack-source-proof.txt","8d71c38b675255f5b8f338e0a5c7ff11f40a8ad7f52ab8eda9a404884fd0c7db"),
                      ("clog-source-proof.txt","5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a"),
                      ("lzo-proof.txt","6ec7bcaf846f369f280fa585a71341f9e0808c293ecf9f4882c0711bd2ff0d53"),
                      ("lzo-archive-headers.txt","8d557eff9d03f0eb685418c8a5ef1559f44b024ce90df3236eb99a4e93eb3265"),
                      ("linked-symbols.txt","ef36151d8c9a3f784220b9bc2ab0191b0b2d03e325fcdc50be1f1a721aa28f7b"),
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
    for symbol in ("CTextureBundleXBT::UnpackFrame","CXBTFReader::Open","CXBTFReader::Close","CXBTFReader::Load",
                   "CServiceBroker::CreateLogging()","CServiceBroker::DestroyLogging()","CLog::GetInstance()","CLog::Log<>",
                   "CLog::Log<unsigned long long, unsigned long long>","CLog::FormatLineBreaks","IPlatformLog::CreatePlatformLog()",
                   "WiiUConsoleSink::sink_it_","lzo1x_decompress_safe","__lzo_init_v2","fopen","fread","fseek"):
        if symbol not in symbols:raise ValueError("Simbolo originale mancante "+symbol)
    archive=(artifact/"lzo-archive-headers.txt").read_text()
    for pattern in (r"Class:\s+ELF32",r"Data:\s+[^\n]*big endian",r"Machine:\s+PowerPC"):
        if len(re.findall(pattern,archive))!=67:raise ValueError("Architettura archive LZO inattesa")
    verify_content(artifact/"content/xbt-fixtures",artifact/"fixtures.sha256")
    return p
def classify(log,mode):
    rows=log.splitlines()
    markers=[(i,line.split("[OSConsole] ",1)[1]) for i,line in enumerate(rows) if "[OSConsole] KODI_UNPACK_" in line]
    success=[i for i,m in markers if m=="KODI_UNPACK_GATE_PASS rc=0 (lettore e LZO, non GUI completa)"]
    exits=[i for i,line in enumerate(rows) if "The title terminated the process by calling coreinit.exit(0)" in line]
    return (oracle.verify(log,guest=True) and len(success)==1 and len(exits)==1 and success[0]<exits[0]
      and mode_verified(log,mode,lambda line:"KODI_UNPACK_START " in line) and "Generated placeholder TitleId: "+TITLE in log
      and "CEMU_PPC_TRAP_TAKEN" not in log and not any("coreinit.exit(1)" in row for row in rows))
def done(log):
    return any(s in log for s in ("KODI_UNPACK_GATE_PASS","KODI_UNPACK_GATE_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
def self_test():
    oracle.self_test()
    expected=["KODI_UNPACK_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures"]+oracle.reader.markers()+oracle.markers()+["ERROR <general>: "+s for s in oracle.ERRORS]+[
        "KODI_UNPACK_GATE_PASS rc=0 (lettore e LZO, non GUI completa)"]
    guest=["[00] [OSConsole] "+row for row in expected]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        rows=["Generated placeholder TitleId: "+TITLE,cpu]+guest+["The title terminated the process by calling coreinit.exit(0)"]
        def test(ls):return classify("\n".join(ls),mode)
        assert test(rows)
        assert not test(rows[1:]) and not test(rows[:1]+rows[2:])
        assert not test(rows[:-1]) and not test(rows+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(rows[:-1]+["The title terminated the process by calling coreinit.exit(1)"])
        assert not test(rows[:2]+[rows[-1]]+rows[2:-1])
    print("KODI_XBT_UNPACK_CEMU_CLASSIFIER_SELF_TEST_PASS (solo classificatore)")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for n in ("package","artifact","output","run-proof","artifact-proof"):parser.add_argument("--"+n,type=Path)
    parser.add_argument("--mode",choices=("jit","interp"))
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.run_proof,a.artifact_proof,a.mode)):parser.error("specificare input e modalita")
    artifact_rows=json.loads(a.artifact_proof.read_text()).get("artifacts",[])
    matches=[row for row in artifact_rows if row.get("id")==ARTIFACT_ID]
    if len(matches)!=1:raise ValueError("Artefatto XBT non univoco nella run")
    verify_run(json.loads(a.run_proof.read_text()),matches[0])
    verify_patched_package(a.package)
    if sha(a.package/"Cemu")!=PACKAGE_SHA or sha(a.package/"SHA256SUMS")!=PACKAGE_MANIFEST:
        raise ValueError("Il provider deve essere il package trap-only gia' verificato")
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
       "original_xbt_guest_pass":bool(good),"compressed_lzo_verified":bool(good),"gui_render_verified":False}
    if good:result.update(reader_checks=28,unpack_checks=16,frame_payloads=3,decoded_payloads=3,malformed_rejected=11,real_clog_errors=6,guest_file_io_verified=True)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
