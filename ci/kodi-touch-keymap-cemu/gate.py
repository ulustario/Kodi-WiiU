#!/usr/bin/env python3
"""Gate tracker touch-keymap originale, provider trap-only gia' verificato."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={CI/"cemu-verified-runtime/launcher.py":"eaade503baaf3d990787906730cbd9106c9706a8",
      CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
      CI.parent/"kodi-touch-keymap-gate/tests/oracle.py":"af7e7e4a522610568479bc444e1e5288644486e6"}
for path,want in PINS.items():
    raw=path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:raise ValueError("Oracolo modificato "+str(path))
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
spec=importlib.util.spec_from_file_location("keymap_oracle",CI.parent/"kodi-touch-keymap-gate/tests/oracle.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
SOURCE="7a30fd1d6251b8f343df1e6cd9439c6f09e5e07c"
BUILD_RUN=53133380218
ARTIFACT_ID=18398648609
ZIP_SHA="2f1148b172a97ba4e74f369c87eb2017ee3eea03e18d1886f949f8ed3328460d"
RPX_SHA="abbea514b541ea499ea4cdb62ea411843864c34611714b92b4483ab6edfafc78"
RPX_SIZE=668943
TITLE="ffffffff3355fbbc"
PROVIDER_RUN=52970184854
PROVIDER_SOURCE="65b843537e458d2c490b1358cc0a4e088ce6e811"
PROVIDER_ARTIFACT=18332008992
PROVIDER_ZIP="6b74474614d3ebbb1a0b856f717fefca0108df96f40dee864b1e4ace0a91cae3"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
HASHES={
 "Kodi-GPL-2.0-or-later":"8c0e6fe8979268b2509827f052ef1a87d5e203a8ddc12abd7362abac0820cddd",
 "Kodi-LICENSE.md":"9d2396ef3e091d3b82bc84143e070700412984e8589513570f54e0675d1e8851",
 "SHA256SUMS":"0ea02261cd7756641e87d2744f27282e36c981c877ba60133e294abb6a8a68f5",
 "FMT-VERSION":"c13d17455f388c5ea953d4879b20c4af126a30d052ddd2b4ceb7f38818c50aa2",
 "SPDLOG-VERSION":"d5d70b91afc38647f25ce3923f729e890dc48d2513606215922bf271854dfcf3",
 "build.log":"3d75e07367ee980a2911f92910f110e1cd07d090b41aa2ae05fd06735e1bef15",
 "clog-source-proof.txt":"5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a",
 "critical-source-proof.txt":"b4c1e55354f74cee9a4e564b9afbaecaa2ffb36cb898f1915eddf64005c5fb2a",
 "fmt-LICENSE.rst":"825c9324e70f8c839c8ba910543dd4a7daee243b86ef960594c11381a19980b8",
 "format-report.txt":"05e94e45aeb5653327ac17798d1b2e58dae996e8be84f486728d4e180b24e28c",
 "gate.map":"2621e5996fee4e241cc56dc125561b35bcd791644fc0d7311463ac235fff4b55",
 "host.log":"e5d6d6ada839c59c96e2ea1c2e17919ed9462c2bdec2998a82b782c889dd9274",
 "input-source-proof.txt":"74f17a3eeb4abb723b12d739e49ba9f1aaa6f6d053c3302e96fb96c422e17d9e",
 "installed.sha256":"f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48",
 "keymap-source-proof.txt":"f6fc261f251fad1f1110758270fcc45a67eb9ac49dd6cbbdc572942559c3c8c3",
 "kodi-wiiu-touch-keymap-gate.rpx":"abbea514b541ea499ea4cdb62ea411843864c34611714b92b4483ab6edfafc78",
 "kodi-wiiu-touch-keymap-gate.wuhb":"06e3f66b41a9a10305458ade58bdf128fb8412dd1ca8e73dd61e46d1b1c98a65",
 "linked-symbols.txt":"cbdea79dff490939a56fca1dc8a808c9d26c6ee6e62aaa89614a2c5759b0e796",
 "log-deps-identity.txt":"7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7",
 "reused-provider-proof.txt":"3b387ea95c5d9f0d022b13725847512c064e0025dea4b1eacc3565d406f67647",
 "source-commit.txt":"303bf01d293fd309df9e43f248eff0284ba1a6185e12ac75802e30a6b1152b33",
 "spdlog-LICENSE":"a7241a379cb98d37788f82c2fc2e484c3ae85dae881fd3406f0637644850926f",
 "spdlog-patch-proof.txt":"d235ed2290867be2cb0b26e8c574b4251f406a0592855aca6986f5ca215d7ab2",
 "target-archive-headers.txt":"baf68aae2479c0da35183adb2c660938fbf5bf9353111233a956b70db639be98",
 "touch-source-proof.txt":"d74beb4c78b148cffa9da5b39d1d436c0bd91b73051c1b7c4c2f8e820feb1d3e",
 "xml/tinyxml-LICENSE.txt":"78863366be287efcd16778469b25d425ae821020432c9035b025274d4f253b40",
 "xml/installed.sha256":"5d57c3428a149de2d43cac71a6264e01a46ac3f337d60ff3200ed27b37a769a1",
 "xml/tinyxml2-LICENSE.txt":"9332252e9b9e46db8285d4a3f0bf25f139bf1dca6781b956d57f2302efca6432",
 "xml/xml-archive-headers.txt":"817ce3b323da072d1800bce637b74b39716deb1764de03d7651939425ff0d194",
 "xml/xml-identity.txt":"c2f0d8ab5838819e7b81743d0397eda32d62067155f33096aab09933e30d2ddb",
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
    p=artifact/"kodi-wiiu-touch-keymap-gate.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX non corrispondente")
    for name,want in HASHES.items():
        f=artifact/name
        if not f.is_file() or f.is_symlink() or sha(f)!=want:raise ValueError("Prova nativa non corrispondente "+name)
    if (artifact/"source-commit.txt").read_text()!=SOURCE+"\n":raise ValueError("Commit della prova non corrispondente")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:raise ValueError("Manifesto RPX non corrispondente")
    if not oracle.verify((artifact/"host.log").read_text()):raise ValueError("Oracolo host originale fallito")
    build=(artifact/"build.log").read_text()
    for x in ("KODI_WIIU_PLATFORM_LOG_LIBRARY_CACHE_VALID","KODI_WIIU_SETTINGS_XML_PREFIX_REUSE","xml-host.tar.gz: OK","KODI_TOUCH_KEYMAP_ORACLE_SELF_TEST_PASS markers=34 logs=2 negative=74","KODI_TOUCH_KEYMAP_ORACLE_HOST_PASS"):
        if x not in build:raise ValueError("Prova build mancante "+x)
    nm=(artifact/"linked-symbols.txt").read_text()
    for x in ("CGenericTouchInputHandler::HandleTouchInput","CGenericTouchActionHandler::OnTap","kodi_vpad_touch::Bridge::Sample","CWindowTranslator::GetVirtualWindow","CWindowTranslator::GetFallbackWindow","KODI::KEYMAP::CTouchTranslator::MapActions","KODI::KEYMAP::CTouchTranslator::TranslateTouchAction","kodi_touch_route::RouteTouch","CAction::CAction","tinyxml2::XMLDocument::Parse","OSInitMutex","OSLockMutex","OSUnlockMutex","CServiceBroker::CreateLogging()","CServiceBroker::DestroyLogging()"):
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
    success=[i for i,l in enumerate(rows) if "[OSConsole] KODI_TOUCH_KEYMAP_PASS" in l]
    exits=[(i,l) for i,l in enumerate(rows) if "The title terminated the process by calling coreinit.exit(" in l]
    title=[i for i,l in enumerate(rows) if "Generated placeholder TitleId: " in l and l.endswith(TITLE)]
    start=[i for i,l in enumerate(rows) if "[OSConsole] KODI_TOUCH_KEYMAP_START " in l]
    return (oracle.verify(log,guest=True) and len(success)==len(exits)==len(title)==len(start)==1 and title[0]<start[0]<success[0]<exits[0][0] and exits[0][1].endswith("coreinit.exit(0)") and launcher.mode_verified(log,mode,lambda l:"KODI_TOUCH_KEYMAP_START " in l) and "CEMU_PPC_TRAP_TAKEN" not in log)
def done(log):
    return any(s in log for s in ("[OSConsole] KODI_TOUCH_KEYMAP_PASS","[OSConsole] KODI_TOUCH_KEYMAP_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
def self_test():
    oracle.self_test()
    expected=list(oracle.MARKERS)
    index=expected.index("KODI_TOUCH_KEYMAP_CHECK unknown_named_xml PASS")
    expected[index:index]=["error <general>: "+l for l in oracle.ERRORS]
    guest=["[OSConsole] "+row for row in expected]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        rows=["Generated placeholder TitleId: "+TITLE,cpu]+guest+["The title terminated the process by calling coreinit.exit(0)"]
        def test(ls):return classify("\n".join(ls),mode)
        assert test(rows)
        assert not test(rows[1:]) and not test(rows[:1]+rows[2:])
        assert not test(rows[:-1]) and not test(rows+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(rows[:-1]+["The title terminated the process by calling coreinit.exit(1)"])
        assert not test(rows[:2]+[rows[-1]]+rows[2:-1])
    print("KODI_TOUCH_KEYMAP_CEMU_CLASSIFIER_SELF_TEST_PASS")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for n in ("package","artifact","output","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):parser.add_argument("--"+n,type=Path)
    parser.add_argument("--mode",choices=("jit","interp"))
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof,a.mode)):parser.error("specificare input immutabili")
    verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),BUILD_RUN,SOURCE,ARTIFACT_ID,"wiiu-kodi-touch-keymap-gate",ZIP_SHA)
    verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_SOURCE,PROVIDER_ARTIFACT,"cemu-trap-experiment-package",PROVIDER_ZIP)
    if launcher.verify_patched_package(a.package)!=(PACKAGE_SHA,PACKAGE_MANIFEST):raise ValueError("Provider non corrispondente")
    verify_deps(json.loads(a.deps_proof.read_text()))
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    runtime=launcher.run_guest(a.package,rpx,a.output,a.mode,180,done)
    log=runtime.pop("log")
    good=classify(log,a.mode) and runtime["cemu_sha256"]==PACKAGE_SHA and runtime["manifest_sha256"]==PACKAGE_MANIFEST and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0)
    result=dict(source=SOURCE,native_run=BUILD_RUN,native_artifact=ARTIFACT_ID,native_zip_sha256=ZIP_SHA,rpx_sha256=RPX_SHA,mode=a.mode,runtime=runtime,original_touch_keymap_guest_pass=bool(good),physical_display_verified=False,full_gui_control_verified=False,runtime_only_deps_verified=True,native_and_provider_external_provenance_verified=True)
    if good:result.update(checks=31,logical_markers=34,original_logger_messages=2,original_tinyxml2_verified=True,synthetic_recognizer_event_to_action_verified=True,original_window_fallback_verified=True,physical_gamepad_touch_verified=False,builtins_execution_verified=False,guest_exit=0)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
