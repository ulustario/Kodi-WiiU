#!/usr/bin/env python3
"""Gate XBT su Cemu trap-only verificato; usa il RPX e file content immutabili."""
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
spec=importlib.util.spec_from_file_location("xbt_oracle",CI.parent/"kodi-xbt-gate/tests/oracle.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
BUILD_RUN=52978460262
ARTIFACT_ID=18335276664
SOURCE="f7a6a24e894a421c99c41adb6563adc8c171c745"
RPX_SHA="46fbd5fcefe2fdb909d4a448cff6e3e383a2d4d11245d42ceef9b2841b7d0a31"
RPX_SIZE=115243
TITLE="ffffffffab8d6821"
ZIP_SHA="b7277787172231440d9d6ec7a04a5db3e4848a476810e8177f04ec4dcc19b71a"
KODI_SOURCE="a3a448d26b8d560a65655dab2cd122994dc4e146"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
ENDIAN="#define WORDS_BIGENDIAN 1\n#define Endian_SwapLE32(X) Endian_Swap32(X)\n#define Endian_SwapLE64(X) Endian_Swap64(X)\n#define __BYTE_ORDER__ __ORDER_BIG_ENDIAN__\n#define __ORDER_BIG_ENDIAN__ 4321\n"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify_run(run,artifact):
    if (run.get("id"),run.get("head_sha"),run.get("conclusion"))!=(BUILD_RUN,SOURCE,"success"):
        raise ValueError("Provenienza run XBT esterna non corrispondente")
    if (artifact.get("id"),artifact.get("name"),artifact.get("digest"),artifact.get("expired"))!=(
        ARTIFACT_ID,"wiiu-kodi-xbt-gate","sha256:"+ZIP_SHA,False):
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
    if len(expected)!=12 or set(p.name for p in content.iterdir())!=set(expected):
        raise ValueError("Contenuto XBT sintetico inatteso")
    for name,value in expected.items():
        path=content/name
        if not path.is_file() or path.is_symlink() or sha(path)!=value:raise ValueError("Fixture XBT alterata")
def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-xbt-gate.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:
        raise ValueError("RPX nativo XBT non corrispondente")
    if (artifact/"SHA256SUMS").read_text()!=RPX_SHA+"  "+p.name+"\n":
        raise ValueError("Manifesto RPX non corrispondente")
    for name,want in (("original-xbt.sha256","593f06a89f6d363f312eb4523fed33f943d6507cd9da722f3c83a7f180b40aa4"),
                      ("staged-xbt.sha256","53cd96aca2e383c9da7fcba05774244a0ae44306aae4cbe342d0f6aac54830a1"),
                      ("fixtures.sha256","e3edd4b3e958fbb463b9cd9e45219e8ebca7ee8d7d65e1542fa63c81fd8aadf7"),
                      ("host.log","aec5ca50651b346b4d9eb5fb86c7ca4d2094ed051eb801bca3e89a2947d08d8f")):
        if sha(artifact/name)!=want:raise ValueError("Manifesto XBT non corrispondente: "+name)
    # Il campo source-pins del progetto nel run storico era vuoto a causa
    # di safe.directory; non inventare il valore. Il run/artifact API lo
    # attestano separatamente e devono essere verificati prima del lancio.
    if (artifact/"source-pins.txt").read_text().splitlines()!=[
        "https://github.com/xbmc/xbmc/tree/"+KODI_SOURCE,
        "https://github.com/ulustario/Kodi-WiiU/tree/"]:
        raise ValueError("Provenienza del run storico mutata")
    if (artifact/"endian-preprocessor.txt").read_text()!=ENDIAN or not oracle.verify((artifact/"host.log").read_text()):
        raise ValueError("Prova endian/host non corrispondente")
    symbols=(artifact/"linked-xbt-nm.txt").read_text()
    for symbol in ("CXBTFReader::Open","CXBTFReader::Close","CXBTFReader::Load","CXBTFReader::GetLastModificationTimestamp",
                   "CXBTFBase::Get","fopen","fread","fseek","kodi_xbt_probe::Run"):
        if symbol not in symbols:raise ValueError("Simbolo originale mancante "+symbol)
    verify_content(artifact/"content/xbt-fixtures",artifact/"fixtures.sha256")
    return p
def classify(log,mode):
    rows=log.splitlines()
    markers=[(i,line.split("[OSConsole] ",1)[1]) for i,line in enumerate(rows) if "[OSConsole] KODI_XBT_" in line]
    success=[i for i,m in markers if m=="KODI_XBT_GATE_PASS rc=0 (lettore bundle, non GUI completa)"]
    exits=[i for i,line in enumerate(rows) if "The title terminated the process by calling coreinit.exit(0)" in line]
    return (oracle.verify(log,guest=True) and len(success)==1 and len(exits)==1 and success[0]<exits[0]
      and mode_verified(log,mode,lambda line:"KODI_XBT_START " in line) and "Generated placeholder TitleId: "+TITLE in log
      and "CEMU_PPC_TRAP_TAKEN" not in log and not any("coreinit.exit(1)" in row for row in rows))
def done(log):
    return any(s in log for s in ("KODI_XBT_GATE_PASS","KODI_XBT_GATE_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
def self_test():
    oracle.self_test()
    expected=["KODI_XBT_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures"]+oracle.markers()+[
        "KODI_XBT_GATE_PASS rc=0 (lettore bundle, non GUI completa)"]
    guest=["[00] [OSConsole] "+row for row in expected]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        rows=["Generated placeholder TitleId: "+TITLE,cpu]+guest+["The title terminated the process by calling coreinit.exit(0)"]
        def test(ls):return classify("\n".join(ls),mode)
        assert test(rows)
        assert not test(rows[1:]) and not test(rows[:1]+rows[2:])
        assert not test(rows[:-1]) and not test(rows+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(rows[:-1]+["The title terminated the process by calling coreinit.exit(1)"])
        assert not test(rows[:2]+[rows[-1]]+rows[2:-1])
    print("KODI_XBT_CEMU_CLASSIFIER_SELF_TEST_PASS (solo classificatore)")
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
       "source_pins_own_commit_field_verified":False,"original_xbt_blob_manifests_verified":True,
       "real_content_files_verified":12,"mode":a.mode,"runtime":runtime,
       "original_xbt_guest_pass":bool(good),"compressed_lzo_verified":False,"gui_render_verified":False}
    if good:result.update(reader_checks=28,frame_payloads=3,malformed_rejected=11,guest_file_io_verified=True)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
