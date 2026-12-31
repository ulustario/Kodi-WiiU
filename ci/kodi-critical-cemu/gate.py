#!/usr/bin/env python3
"""Gate del vero CriticalSection su Cemu trap-only immutabile."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
from launcher import verify_patched_package,run_guest,mode_verified
from install_runtime_deps import SONAMES,INDEX_SHA,CEMU_SHA,MANIFEST_SHA
spec=importlib.util.spec_from_file_location("critical_oracle",CI.parent/"kodi-critical-gate/tests/oracle.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
BUILD_RUN=52984243809
ARTIFACT_ID=18336449793
SOURCE="5d89e37738ee6ab2bd2d95609a1745b1b983aa7e"
RPX_SHA="de86bb59789523ff7718b205b2b1859222f47a25c3d3d7a16a9096c636801b8c"
RPX_SIZE=95857
TITLE="ffffffffbc76fe81"
ZIP_SHA="753bfbaedcc3b580220545e5c5f9167313f82a5270b25138767777c73fbac2b4"
KODI_SOURCE="a3a448d26b8d560a65655dab2cd122994dc4e146"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify_run(run,artifact):
    if (run.get("id"),run.get("head_sha"),run.get("conclusion"))!=(BUILD_RUN,SOURCE,"success"):
        raise ValueError("Provenienza run CriticalSection non corrispondente")
    if (artifact.get("id"),artifact.get("name"),artifact.get("digest"),artifact.get("expired"))!=(
        ARTIFACT_ID,"wiiu-kodi-critical-gate","sha256:"+ZIP_SHA,False):
        raise ValueError("Artefatto CriticalSection non corrispondente")
    proof=artifact.get("workflow_run") or {}
    if proof.get("id")!=BUILD_RUN or proof.get("head_sha")!=SOURCE:raise ValueError("Head artefatto inatteso")
def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-critical-gate.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:
        raise ValueError("RPX nativo CriticalSection non corrispondente")
    if (artifact/"SHA256SUMS").read_text()!=RPX_SHA+"  "+p.name+"\n":
        raise ValueError("Manifesto RPX non corrispondente")
    for name,want in (("source-proof.txt","b4c1e55354f74cee9a4e564b9afbaecaa2ffb36cb898f1915eddf64005c5fb2a"),
                      ("target-preprocessor.txt","f5e86f5f72a4fb237f7b31159bd6adfa4f882fe36f4f5dee881ab314604128e3"),
                      ("linked-symbols.txt","75ee0d9404119a82873913fa6fe03155add7a75cc83a4476ded8d5f185b2c4fb"),
                      ("host.log","232e0e19e065d23bc44252affc0df73ea382ada641d9ca8dd531685689da9769"),
                      ("toolchain.txt","e097a3610d33c43262e2f8d800bda547b52ff76edd0849f043f5255df79579d0"),
                      ("wut-provider.sha256","8c8dcd384e4beb79f5e4d5c966eea4c5934f430261cffc5a391bf4e55bcce493")):
        if sha(artifact/name)!=want:raise ValueError("Manifesto CriticalSection inatteso "+name)
    if (artifact/"source-pins.txt").read_text().splitlines()!=[
        "https://github.com/xbmc/xbmc/tree/"+KODI_SOURCE,
        "https://github.com/ulustario/Kodi-WiiU/tree/"+SOURCE] or (artifact/"source-commit.txt").read_text()!=SOURCE+"\n":
        raise ValueError("Provenienza sorgenti non corrispondente")
    if not oracle.verify((artifact/"host.log").read_text()):
        raise ValueError("Prova host CriticalSection non corrispondente")
    symbols=(artifact/"linked-symbols.txt").read_text()
    for symbol in ("OSInitMutex","OSLockMutex","OSTryLockMutex","OSUnlockMutex","OSCreateThread","OSJoinThread","kodi_critical::Run"):
        if symbol not in symbols:raise ValueError("Simbolo nativo mancante "+symbol)
    return p
def verify_deps(proof):
    if (proof.get("runtime_only"),proof.get("provider_binary_sha256"),proof.get("provider_manifest_sha256"),
        proof.get("ubuntu_contents_index_sha256"))!=(True,CEMU_SHA,MANIFEST_SHA,INDEX_SHA):
        raise ValueError("Provenienza runtime-only non corrispondente")
    rows=proof.get("actual_direct_sonames",{})
    if set(rows)!=set(SONAMES):raise ValueError("SONAME inattesi")
    for name,p in rows.items():
        if p.get("package")!=SONAMES[name] or p.get("architecture")!="amd64" or not p.get("version") or not p.get("loaded_path"):
            raise ValueError("Pacchetto reale non corrispondente "+name)
def classify(log,mode):
    rows=log.splitlines()
    markers=[(i,line.split("[OSConsole] ",1)[1]) for i,line in enumerate(rows) if "[OSConsole] KODI_CRITICAL_" in line]
    success=[i for i,m in markers if m=="KODI_CRITICAL_GATE_PASS rc=0 (mutex ricorsivo, non condition variable)"]
    exits=[i for i,line in enumerate(rows) if "The title terminated the process by calling coreinit.exit(0)" in line]
    return (oracle.verify(log,guest=True) and len(success)==1 and len(exits)==1 and success[0]<exits[0]
      and mode_verified(log,mode,lambda line:"KODI_CRITICAL_START " in line) and "Generated placeholder TitleId: "+TITLE in log
      and "CEMU_PPC_TRAP_TAKEN" not in log and not any("coreinit.exit(1)" in row for row in rows))
def done(log):
    return any(s in log for s in ("KODI_CRITICAL_GATE_PASS","KODI_CRITICAL_GATE_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
def self_test():
    oracle.self_test()
    expected=["KODI_CRITICAL_START provider=OSMutex endian=big pointer=32"]+oracle.markers()+[
        "KODI_CRITICAL_GATE_PASS rc=0 (mutex ricorsivo, non condition variable)"]
    guest=["[00] [OSConsole] "+row for row in expected]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        rows=["Generated placeholder TitleId: "+TITLE,cpu]+guest+["The title terminated the process by calling coreinit.exit(0)"]
        def test(ls):return classify("\n".join(ls),mode)
        assert test(rows)
        assert not test(rows[1:]) and not test(rows[:1]+rows[2:])
        assert not test(rows[:-1]) and not test(rows+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(rows[:-1]+["The title terminated the process by calling coreinit.exit(1)"])
        assert not test(rows[:2]+[rows[-1]]+rows[2:-1])
    print("KODI_CRITICAL_CEMU_CLASSIFIER_SELF_TEST_PASS (solo classificatore)")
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
    if len(matches)!=1:raise ValueError("Artefatto CriticalSection non univoco nella run")
    verify_run(json.loads(a.run_proof.read_text()),matches[0])
    verify_patched_package(a.package)
    if sha(a.package/"Cemu")!=CEMU_SHA or sha(a.package/"SHA256SUMS")!=MANIFEST_SHA:
        raise ValueError("Provider trap-only non corrispondente")
    verify_deps(json.loads(a.deps_proof.read_text()))
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="kodi-critical-title-") as temp:
        t=Path(temp);code=t/"code";code.mkdir();target=code/rpx.name
        shutil.copyfile(rpx,target)
        if sha(target)!=RPX_SHA:raise ValueError("Copia RPX alterata")
        runtime=run_guest(a.package,target,a.output,a.mode,180,done,capture=False)
    log=runtime.pop("log")
    good=classify(log,a.mode) and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (
        runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0)
    result={"native_run":BUILD_RUN,"native_artifact":ARTIFACT_ID,"source":SOURCE,"rpx_sha256":RPX_SHA,
       "artifact_zip_sha256":ZIP_SHA,"source_pins_verified":True,"runtime_only_deps_verified":True,
       "mode":a.mode,"runtime":runtime,"original_counting_lock_guest_pass":bool(good),
       "hardware_verified":False,"priority_inheritance_verified":False,"condition_variable_verified":False}
    if good:result.update(lock_checks=16,recursive_exit_restore_verified=True,actual_two_thread_contention_verified=True)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
