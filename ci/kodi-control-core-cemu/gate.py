#!/usr/bin/env python3
"""Gate controllo GUI base originale, provider trap-only gia' verificato."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={CI/"cemu-verified-runtime/launcher.py":"eaade503baaf3d990787906730cbd9106c9706a8",
      CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
      CI.parent/"kodi-control-core-gate/tests/oracle.py":"b29a3389c8b0d58f455d213b5be99d3daaf3c3fa"}
for path,want in PINS.items():
    raw=path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:raise ValueError("Oracolo modificato "+str(path))
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
spec=importlib.util.spec_from_file_location("control_oracle",CI.parent/"kodi-control-core-gate/tests/oracle.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
SOURCE="4c40ab46fd3a2c3243b283464665494fe3ccb60d"
BUILD_RUN=53135138154
ARTIFACT_ID=18399763926
ZIP_SHA="74940ddc07ca4b81b4cf5463ea841c374ef3de0696518884caf2d4d326704088"
RPX_SHA="d0c98d8048288c3cffe7e1ba93acab595b0e8b04347d327d85fca414393002c6"
RPX_SIZE=652626
TITLE="ffffffff6c408eb4"
PROVIDER_RUN=52970184854
PROVIDER_SOURCE="65b843537e458d2c490b1358cc0a4e088ce6e811"
PROVIDER_ARTIFACT=18332008992
PROVIDER_ZIP="6b74474614d3ebbb1a0b856f717fefca0108df96f40dee864b1e4ace0a91cae3"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
HASHES={
 "FMT-VERSION":"c13d17455f388c5ea953d4879b20c4af126a30d052ddd2b4ceb7f38818c50aa2",
 "Kodi-GPL-2.0-or-later":"8c0e6fe8979268b2509827f052ef1a87d5e203a8ddc12abd7362abac0820cddd",
 "Kodi-LICENSE.md":"9d2396ef3e091d3b82bc84143e070700412984e8589513570f54e0675d1e8851",
 "SHA256SUMS":"538d20c036f2ace752fb829a63189e441fc97bf5e0899d332ae31257932a97db",
 "SPDLOG-VERSION":"d5d70b91afc38647f25ce3923f729e890dc48d2513606215922bf271854dfcf3",
 "build.log":"93c697e7e81aced0fad90b45e403c561d982791e0577543db768c8e97c311eae",
 "clog-source-proof.txt":"5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a",
 "control-source-proof.txt":"9ceb674f1754ffe2d5ac90b6b8890dc360c1ce14b0a6654b23400f7dd2314a09",
 "fail-closed-no-condition.log":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
 "fail-closed-no-graphics.log":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
 "fmt-LICENSE.rst":"825c9324e70f8c839c8ba910543dd4a7daee243b86ef960594c11381a19980b8",
 "format-report.txt":"0125d6e9b2e0037109a62a963c09337821e48bc1996216451904b800eaf69308",
 "gate.map":"563a95c9bd66da8e5764db0646d9da8545c06c52415ad826191f4c752da12e7d",
 "graphic-original.sha256":"c4c418422afbd2086a537828ec51001d0fd1230bc2c83dd4089a36f287211c42",
 "graphic-staged.sha256":"92f4f7269cf4372d3f0819aa177fd1b8d694c9ce6d268e3c07946cc40e62abd8",
 "gui-action-source-proof.txt":"57f69ca601cbcd6e8eb7dbbe9d7123fe410be6d6eae3431ea64b08abddd4bfc7",
 "host.log":"b6539be2df7b65592bcd5d2a3ffec9b8998f49fad2bc8d006809c96ceaa9eb22",
 "input-source-proof.txt":"74f17a3eeb4abb723b12d739e49ba9f1aaa6f6d053c3302e96fb96c422e17d9e",
 "installed.sha256":"f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48",
 "kodi-wiiu-control-core-gate.rpx":"d0c98d8048288c3cffe7e1ba93acab595b0e8b04347d327d85fca414393002c6",
 "kodi-wiiu-control-core-gate.wuhb":"fd802becf833cd37d71e9b299b6a8419b251e6a5f4600d8353334d747ea6ac3e",
 "linked-symbols.txt":"79c94849f4ee4d8d812be21ddf0bbb7f34f3620030c19214ac9caf59618e7f82",
 "log-deps-identity.txt":"7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7",
 "source-commit.txt":"96919125c56659956b436ec71578491d114ca0480f69dc41fe4d51aa521b2838",
 "spdlog-LICENSE":"a7241a379cb98d37788f82c2fc2e484c3ae85dae881fd3406f0637644850926f",
 "spdlog-patch-proof.txt":"d235ed2290867be2cb0b26e8c574b4251f406a0592855aca6986f5ca215d7ab2",
 "target-archive-headers.txt":"baf68aae2479c0da35183adb2c660938fbf5bf9353111233a956b70db639be98",
 "visible-source-proof.txt":"1f4cab143f26f78352b7c5c3fafff421e2299fc2749577271fe8a4bcdb110c1c",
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
    p=artifact/"kodi-wiiu-control-core-gate.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX non corrispondente")
    for name,want in HASHES.items():
        f=artifact/name
        if not f.is_file() or f.is_symlink() or sha(f)!=want:raise ValueError("Prova nativa non corrispondente "+name)
    if (artifact/"source-commit.txt").read_text()!=SOURCE+"\n":raise ValueError("Commit della prova non corrispondente")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:raise ValueError("Manifesto RPX non corrispondente")
    if not oracle.verify((artifact/"host.log").read_text()):raise ValueError("Oracolo host originale fallito")
    build=(artifact/"build.log").read_text()
    for x in ("KODI_WIIU_PLATFORM_LOG_LIBRARY_CACHE_VALID","KODI_CONTROL_CORE_BOUNDARY_FAIL_CLOSED --no-graphics rc=134","KODI_CONTROL_CORE_BOUNDARY_FAIL_CLOSED --no-condition rc=134","KODI_CONTROL_CORE_ORACLE_SELF_TEST_PASS markers=38 logs=1 negative=80","KODI_CONTROL_CORE_ORACLE_HOST_PASS"):
        if x not in build:raise ValueError("Prova build mancante "+x)
    nm=(artifact/"linked-symbols.txt").read_text()
    for x in ("CGUIControl::OnAction","CGUIControl::OnMessage","CGUIControl::Navigate","CGUIControl::SendMouseEvent","CGUIControl::SetFocus","CGUIControl::CanFocus()","CGUIControl::SetVisible","CGUIControl::SetPosition","CGUIControl::DoProcess","CGUIControl::DoRender","CGUIAction::ExecuteActions","CAnimation::CheckCondition","CGUIMessage::CGUIMessage","KODI::GUILIB::GUIINFO::CGUIInfoBool::Parse","CServiceBroker::CreateLogging()","CServiceBroker::DestroyLogging()"):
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
    success=[i for i,l in enumerate(rows) if "[OSConsole] KODI_CONTROL_CORE_PASS" in l]
    exits=[(i,l) for i,l in enumerate(rows) if "The title terminated the process by calling coreinit.exit(" in l]
    title=[i for i,l in enumerate(rows) if "Generated placeholder TitleId: " in l and l.endswith(TITLE)]
    start=[i for i,l in enumerate(rows) if "[OSConsole] KODI_CONTROL_CORE_START " in l]
    return (oracle.verify(log,guest=True) and len(success)==len(exits)==len(title)==len(start)==1 and title[0]<start[0]<success[0]<exits[0][0] and exits[0][1].endswith("coreinit.exit(0)") and launcher.mode_verified(log,mode,lambda l:"KODI_CONTROL_CORE_START " in l) and "CEMU_PPC_TRAP_TAKEN" not in log)
def done(log):
    return any(s in log for s in ("[OSConsole] KODI_CONTROL_CORE_PASS","[OSConsole] KODI_CONTROL_CORE_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
def self_test():
    oracle.self_test()
    expected=list(oracle.MARKERS)
    index=expected.index("KODI_CONTROL_CORE_CHECK disable PASS")
    expected[index:index]=["error <general>: "+oracle.ERROR]
    guest=["[OSConsole] "+row for row in expected]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        rows=["Generated placeholder TitleId: "+TITLE,cpu]+guest+["The title terminated the process by calling coreinit.exit(0)"]
        def test(ls):return classify("\n".join(ls),mode)
        assert test(rows)
        assert not test(rows[1:]) and not test(rows[:1]+rows[2:])
        assert not test(rows[:-1]) and not test(rows+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(rows[:-1]+["The title terminated the process by calling coreinit.exit(1)"])
        assert not test(rows[:2]+[rows[-1]]+rows[2:-1])
    print("KODI_CONTROL_CORE_CEMU_CLASSIFIER_SELF_TEST_PASS")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for n in ("package","artifact","output","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):parser.add_argument("--"+n,type=Path)
    parser.add_argument("--mode",choices=("jit","interp"))
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof,a.mode)):parser.error("specificare input immutabili")
    verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),BUILD_RUN,SOURCE,ARTIFACT_ID,"wiiu-kodi-control-core-gate",ZIP_SHA)
    verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_SOURCE,PROVIDER_ARTIFACT,"cemu-trap-experiment-package",PROVIDER_ZIP)
    if launcher.verify_patched_package(a.package)!=(PACKAGE_SHA,PACKAGE_MANIFEST):raise ValueError("Provider non corrispondente")
    verify_deps(json.loads(a.deps_proof.read_text()))
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    runtime=launcher.run_guest(a.package,rpx,a.output,a.mode,180,done)
    log=runtime.pop("log")
    good=classify(log,a.mode) and runtime["cemu_sha256"]==PACKAGE_SHA and runtime["manifest_sha256"]==PACKAGE_MANIFEST and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0)
    result=dict(source=SOURCE,native_run=BUILD_RUN,native_artifact=ARTIFACT_ID,native_zip_sha256=ZIP_SHA,rpx_sha256=RPX_SHA,mode=a.mode,runtime=runtime,original_control_core_guest_pass=bool(good),physical_display_verified=False,full_gui_control_verified=False,runtime_only_deps_verified=True,native_and_provider_external_provenance_verified=True)
    if good:result.update(checks=35,logical_markers=38,original_logger_messages=1,original_navigation_verified=True,focus_and_visibility_verified=True,synthetic_pointer_ingress_verified=True,owned_action_message_verified=True,host_unavailable_graphics_and_condition_fail_closed=True,gui_do_render_verified=False,gui_do_process_verified=False,physical_gamepad_touch_verified=False,builtins_execution_verified=False,guest_exit=0)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
