#!/usr/bin/env python3
"""Gate azioni GUI originale, provider trap-only gia' verificato."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={CI/"cemu-verified-runtime/launcher.py":"eaade503baaf3d990787906730cbd9106c9706a8",
      CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
      CI.parent/"kodi-gui-action-gate/tests/oracle.py":"c4ed893fada46672e9a3aae3d5f8fc6a6b2fefcb"}
for path,want in PINS.items():
    raw=path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:raise ValueError("Oracolo modificato "+str(path))
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
spec=importlib.util.spec_from_file_location("action_oracle",CI.parent/"kodi-gui-action-gate/tests/oracle.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
SOURCE="b5c4d6fbb14445819408f2468972fef1816ec28d"
BUILD_RUN=53133614297
ARTIFACT_ID=18399162903
ZIP_SHA="0b4fe39605b30cbfd59ebedccd8b0acd671cacc3d6ba2c8e8dc9279a103db2ad"
RPX_SHA="9ed8301c9a290ff6553652fce82845b51b8301b6778d45cca43f67e25e8e6986"
RPX_SIZE=107959
TITLE="ffffffff16b2c29a"
PROVIDER_RUN=52970184854
PROVIDER_SOURCE="65b843537e458d2c490b1358cc0a4e088ce6e811"
PROVIDER_ARTIFACT=18332008992
PROVIDER_ZIP="6b74474614d3ebbb1a0b856f717fefca0108df96f40dee864b1e4ace0a91cae3"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
HASHES={
 "Kodi-GPL-2.0-or-later":"8c0e6fe8979268b2509827f052ef1a87d5e203a8ddc12abd7362abac0820cddd",
 "FMT-VERSION":"c13d17455f388c5ea953d4879b20c4af126a30d052ddd2b4ceb7f38818c50aa2",
 "Kodi-LICENSE.md":"9d2396ef3e091d3b82bc84143e070700412984e8589513570f54e0675d1e8851",
 "SHA256SUMS":"da31b1e61888dbe0274173923f073d88fe5de53484a0f70fce5153fd60d7192a",
 "SPDLOG-VERSION":"d5d70b91afc38647f25ce3923f729e890dc48d2513606215922bf271854dfcf3",
 "build.log":"e5a307e1cc96c11c32bd727e48f2f2466bcf278a4a6bb218af6b8f40427082de",
 "fmt-LICENSE.rst":"825c9324e70f8c839c8ba910543dd4a7daee243b86ef960594c11381a19980b8",
 "format-report.txt":"313c4b10f689c60542951f1b9d7bf7bffd1e4279bdd3e21c7cd9c239d2ede4e3",
 "gate.map":"c90447d1aef8379a1c249402a4c7ab9edd47124888eb03e17897b7dbb739b57e",
 "gui-action-source-proof.txt":"57f69ca601cbcd6e8eb7dbbe9d7123fe410be6d6eae3431ea64b08abddd4bfc7",
 "host.log":"3afd173b9f618bf5441837c4604d6f5036dc1b40b713a0558064a7de35cbac50",
 "input-source-proof.txt":"74f17a3eeb4abb723b12d739e49ba9f1aaa6f6d053c3302e96fb96c422e17d9e",
 "installed.sha256":"f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48",
 "kodi-wiiu-gui-action-gate.rpx":"9ed8301c9a290ff6553652fce82845b51b8301b6778d45cca43f67e25e8e6986",
 "kodi-wiiu-gui-action-gate.wuhb":"dcfb1e6bd960c74c2800b84757786e8e54a538c6ec18d7e4643611d188e4f0eb",
 "linked-symbols.txt":"33f49de1d757407ba70f558fdd0f438be490d22959921a56eaefec671cf67b3b",
 "log-deps-identity.txt":"7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7",
 "source-commit.txt":"9b7c2deaaa21a4fc55709fb3787ee021a4f6d3da1b44b98fb1589ad36f9bbc7c",
 "spdlog-LICENSE":"a7241a379cb98d37788f82c2fc2e484c3ae85dae881fd3406f0637644850926f",
 "spdlog-patch-proof.txt":"d235ed2290867be2cb0b26e8c574b4251f406a0592855aca6986f5ca215d7ab2",
 "target-archive-headers.txt":"baf68aae2479c0da35183adb2c660938fbf5bf9353111233a956b70db639be98",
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
    p=artifact/"kodi-wiiu-gui-action-gate.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX non corrispondente")
    for name,want in HASHES.items():
        f=artifact/name
        if not f.is_file() or f.is_symlink() or sha(f)!=want:raise ValueError("Prova nativa non corrispondente "+name)
    if (artifact/"source-commit.txt").read_text()!=SOURCE+"\n":raise ValueError("Commit della prova non corrispondente")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:raise ValueError("Manifesto RPX non corrispondente")
    if not oracle.verify((artifact/"host.log").read_text()):raise ValueError("Oracolo host originale fallito")
    build=(artifact/"build.log").read_text()
    for x in ("KODI_WIIU_PLATFORM_LOG_LIBRARY_CACHE_VALID","KODI_GUI_ACTION_ORACLE_SELF_TEST_PASS markers=22 negative=45","KODI_GUI_ACTION_ORACLE_HOST_PASS"):
        if x not in build:raise ValueError("Prova build mancante "+x)
    nm=(artifact/"linked-symbols.txt").read_text()
    for x in ("CGUIAction::ExecuteActions","CGUIAction::GetNavigation","CGUIAction::SetNavigation","CGUIAction::HasActionsMeetingCondition","CGUIMessage::SetStringParam","CGUIMessage::CGUIMessage","CGUIMessage::~CGUIMessage"):
        if not re.search(r"^[0-9a-f]+ T "+re.escape(x),nm,re.M):raise ValueError("Simbolo nativo assente "+x)
    return p
def verify_deps(proof):
    if (proof.get("runtime_only"),proof.get("provider_binary_sha256"),proof.get("provider_manifest_sha256"),proof.get("ubuntu_contents_index_sha256"))!=(True,PACKAGE_SHA,PACKAGE_MANIFEST,INDEX_SHA):raise ValueError("Runtime non corrispondente")
    rows=proof.get("actual_direct_sonames",{})
    if set(rows)!=set(SONAMES):raise ValueError("SONAME inattesi")
    for name,p in rows.items():
        if p.get("package")!=SONAMES[name] or p.get("architecture")!="amd64" or not p.get("version") or not p.get("loaded_path"):raise ValueError("Pacchetto reale non corrispondente "+name)
def classify(log,mode):
    rows=log.splitlines()
    success=[i for i,l in enumerate(rows) if "[OSConsole] KODI_GUI_ACTION_PASS" in l]
    exits=[(i,l) for i,l in enumerate(rows) if "The title terminated the process by calling coreinit.exit(" in l]
    title=[i for i,l in enumerate(rows) if "Generated placeholder TitleId: " in l and l.endswith(TITLE)]
    start=[i for i,l in enumerate(rows) if "[OSConsole] KODI_GUI_ACTION_START " in l]
    return (oracle.verify(log,guest=True) and len(success)==len(exits)==len(title)==len(start)==1 and title[0]<start[0]<success[0]<exits[0][0] and exits[0][1].endswith("coreinit.exit(0)") and launcher.mode_verified(log,mode,lambda l:"KODI_GUI_ACTION_START " in l) and "CEMU_PPC_TRAP_TAKEN" not in log)
def done(log):
    return any(s in log for s in ("[OSConsole] KODI_GUI_ACTION_PASS","[OSConsole] KODI_GUI_ACTION_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
def self_test():
    oracle.self_test()
    expected=list(oracle.MARKERS)
    guest=["[OSConsole] "+row for row in expected]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        rows=["Generated placeholder TitleId: "+TITLE,cpu]+guest+["The title terminated the process by calling coreinit.exit(0)"]
        def test(ls):return classify("\n".join(ls),mode)
        assert test(rows)
        assert not test(rows[1:]) and not test(rows[:1]+rows[2:])
        assert not test(rows[:-1]) and not test(rows+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(rows[:-1]+["The title terminated the process by calling coreinit.exit(1)"])
        assert not test(rows[:2]+[rows[-1]]+rows[2:-1])
    print("KODI_GUI_ACTION_CEMU_CLASSIFIER_SELF_TEST_PASS")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for n in ("package","artifact","output","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):parser.add_argument("--"+n,type=Path)
    parser.add_argument("--mode",choices=("jit","interp"))
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof,a.mode)):parser.error("specificare input immutabili")
    verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),BUILD_RUN,SOURCE,ARTIFACT_ID,"wiiu-kodi-gui-action-gate",ZIP_SHA)
    verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_SOURCE,PROVIDER_ARTIFACT,"cemu-trap-experiment-package",PROVIDER_ZIP)
    if launcher.verify_patched_package(a.package)!=(PACKAGE_SHA,PACKAGE_MANIFEST):raise ValueError("Provider non corrispondente")
    verify_deps(json.loads(a.deps_proof.read_text()))
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    runtime=launcher.run_guest(a.package,rpx,a.output,a.mode,180,done)
    log=runtime.pop("log")
    good=classify(log,a.mode) and runtime["cemu_sha256"]==PACKAGE_SHA and runtime["manifest_sha256"]==PACKAGE_MANIFEST and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0)
    result=dict(source=SOURCE,native_run=BUILD_RUN,native_artifact=ARTIFACT_ID,native_zip_sha256=ZIP_SHA,rpx_sha256=RPX_SHA,mode=a.mode,runtime=runtime,original_gui_action_guest_pass=bool(good),physical_display_verified=False,full_gui_control_verified=False,runtime_only_deps_verified=True,native_and_provider_external_provenance_verified=True)
    if good:result.update(checks=19,logical_markers=22,original_navigation_verified=True,condition_callback_boundary_verified=True,owned_message_dispatch_verified=True,snapshot_during_dispatch_verified=True,builtins_execution_verified=False,guest_exit=0)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
