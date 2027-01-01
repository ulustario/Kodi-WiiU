#!/usr/bin/env python3
"""Gate tracker vpad-touch originale, provider trap-only gia' verificato."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={CI/"cemu-verified-runtime/launcher.py":"eaade503baaf3d990787906730cbd9106c9706a8",
      CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
      CI.parent/"kodi-vpad-touch-gate/tests/oracle.py":"0f648135179bf051326ea097bc7e77915828b9f7"}
for path,want in PINS.items():
    raw=path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:raise ValueError("Oracolo modificato "+str(path))
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
spec=importlib.util.spec_from_file_location("touch_oracle",CI.parent/"kodi-vpad-touch-gate/tests/oracle.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
SOURCE="d7143d6375c40a99387ee430e6008f36ab5acb14"
BUILD_RUN=53132705019
ARTIFACT_ID=18398314704
ZIP_SHA="ffc3f9bc6ab9a39321a3b3006cff35e838157883e78df41305f6f7022c9b1240"
RPX_SHA="d622b9d6fd9be20229995f04cb5c9c2fa70dcc183bfb5a8dab594da4bcb08d75"
RPX_SIZE=619735
TITLE="ffffffff1cea4747"
PROVIDER_RUN=52970184854
PROVIDER_SOURCE="65b843537e458d2c490b1358cc0a4e088ce6e811"
PROVIDER_ARTIFACT=18332008992
PROVIDER_ZIP="6b74474614d3ebbb1a0b856f717fefca0108df96f40dee864b1e4ace0a91cae3"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
HASHES={
 "FMT-VERSION":"c13d17455f388c5ea953d4879b20c4af126a30d052ddd2b4ceb7f38818c50aa2",
 "Kodi-LICENSE.md":"9d2396ef3e091d3b82bc84143e070700412984e8589513570f54e0675d1e8851",
 "Kodi-GPL-2.0-or-later":"8c0e6fe8979268b2509827f052ef1a87d5e203a8ddc12abd7362abac0820cddd",
 "SHA256SUMS":"514184bbbba4e4ce20feced07f65ab518139552209a65e0ba6050858b94ab201",
 "SPDLOG-VERSION":"d5d70b91afc38647f25ce3923f729e890dc48d2513606215922bf271854dfcf3",
 "clog-source-proof.txt":"5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a",
 "build.log":"4f147e1f285fe700a7cb447b85bc25c49fe16427d9001d51723360e0a44633fe",
 "critical-source-proof.txt":"b4c1e55354f74cee9a4e564b9afbaecaa2ffb36cb898f1915eddf64005c5fb2a",
 "fmt-LICENSE.rst":"825c9324e70f8c839c8ba910543dd4a7daee243b86ef960594c11381a19980b8",
 "format-report.txt":"714618a38fe0ab7480979519e24e46cd014fe4565a0d89c9388d3c48ec018c22",
 "gate.map":"c9464b1a85246cae49a0b6c0e0573d1528158ca18545bdfe01df7f881017c9eb",
 "host.log":"c0fe7361525e3d15cf6bee3d659ec6b90f2e0a74da2d61c8e5382781ec05c3d6",
 "input-source-proof.txt":"74f17a3eeb4abb723b12d739e49ba9f1aaa6f6d053c3302e96fb96c422e17d9e",
 "installed.sha256":"f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48",
 "kodi-wiiu-vpad-touch-gate.rpx":"d622b9d6fd9be20229995f04cb5c9c2fa70dcc183bfb5a8dab594da4bcb08d75",
 "kodi-wiiu-vpad-touch-gate.wuhb":"bd05f6c77ee4ff4767d742add9cee6758e14a29b57907a99a53be756c1cf9966",
 "linked-symbols.txt":"84f4e7f33bfc82f8e7523c0ba6354a5bc240849f13d16e136106e9aab151f9e3",
 "log-deps-identity.txt":"7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7",
 "reused-provider-proof.txt":"3b387ea95c5d9f0d022b13725847512c064e0025dea4b1eacc3565d406f67647",
 "source-commit.txt":"ba78175b1d67d7063a3dd512c0a045fa8a02723f504566c267ac51bb52842ba7",
 "spdlog-LICENSE":"a7241a379cb98d37788f82c2fc2e484c3ae85dae881fd3406f0637644850926f",
 "spdlog-patch-proof.txt":"d235ed2290867be2cb0b26e8c574b4251f406a0592855aca6986f5ca215d7ab2",
 "target-archive-headers.txt":"baf68aae2479c0da35183adb2c660938fbf5bf9353111233a956b70db639be98",
 "touch-source-proof.txt":"d74beb4c78b148cffa9da5b39d1d436c0bd91b73051c1b7c4c2f8e820feb1d3e",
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
    p=artifact/"kodi-wiiu-vpad-touch-gate.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX non corrispondente")
    for name,want in HASHES.items():
        f=artifact/name
        if not f.is_file() or f.is_symlink() or sha(f)!=want:raise ValueError("Prova nativa non corrispondente "+name)
    if (artifact/"source-commit.txt").read_text()!=SOURCE+"\n":raise ValueError("Commit della prova non corrispondente")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:raise ValueError("Manifesto RPX non corrispondente")
    if not oracle.verify((artifact/"host.log").read_text()):raise ValueError("Oracolo host originale fallito")
    build=(artifact/"build.log").read_text()
    for x in ("KODI_WIIU_PLATFORM_LOG_LIBRARY_CACHE_VALID","KODI_VPAD_TOUCH_ORACLE_SELF_TEST_PASS host=25 guest=27 negative=109","KODI_VPAD_TOUCH_ORACLE_HOST_PASS"):
        if x not in build:raise ValueError("Prova build mancante "+x)
    nm=(artifact/"linked-symbols.txt").read_text()
    for x in ("CGenericTouchInputHandler::HandleTouchInput","CGenericTouchInputHandler::UpdateTouchPointer","CGenericTouchInputHandler::AdvanceHold","CGenericTouchActionHandler::OnTap","CGenericTouchActionHandler::OnLongPress","CGenericTouchActionHandler::OnSwipe","CGenericTouchActionHandler::OnTouchGesturePan","CGenericTouchSwipeDetector::OnTouchUp","kodi_vpad_touch::Bridge::Sample","kodi_vpad_touch::Poll","VPADRead","VPADGetTPCalibratedPointEx","OSInitMutex","OSLockMutex","OSUnlockMutex","CServiceBroker::CreateLogging()","CServiceBroker::DestroyLogging()"):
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
    success=[i for i,l in enumerate(rows) if "[OSConsole] KODI_VPAD_TOUCH_PASS" in l]
    exits=[(i,l) for i,l in enumerate(rows) if "The title terminated the process by calling coreinit.exit(" in l]
    title=[i for i,l in enumerate(rows) if "Generated placeholder TitleId: " in l and l.endswith(TITLE)]
    start=[i for i,l in enumerate(rows) if "[OSConsole] KODI_VPAD_TOUCH_START " in l]
    return (oracle.verify(log,guest=True) and len(success)==len(exits)==len(title)==len(start)==1 and title[0]<start[0]<success[0]<exits[0][0] and exits[0][1].endswith("coreinit.exit(0)") and launcher.mode_verified(log,mode,lambda l:"KODI_VPAD_TOUCH_START " in l) and "CEMU_PPC_TRAP_TAKEN" not in log)
def done(log):
    return any(s in log for s in ("[OSConsole] KODI_VPAD_TOUCH_PASS","[OSConsole] KODI_VPAD_TOUCH_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
def self_test():
    oracle.self_test()
    expected=list(oracle.MARKERS)
    expected=expected[:-2]+["KODI_VPAD_TOUCH_NATIVE_POLL count=1 error=0 touched=0 calibration_called=0 calibrated_valid=0 xy=0,0 physical=NOT_VERIFIED","KODI_VPAD_TOUCH_NATIVE_CALIBRATION synthetic_raw=2048,2048 got=426,239 validity=0 touched=1 valid=1 physical=NOT_VERIFIED"]+expected[-2:]
    guest=["[OSConsole] "+row for row in expected]
    for mode,cpu in (("interp","Recompiler disabled. Command line --force-interpreter was passed"),("jit","Recompiler initialized")):
        rows=["Generated placeholder TitleId: "+TITLE,cpu]+guest+["The title terminated the process by calling coreinit.exit(0)"]
        def test(ls):return classify("\n".join(ls),mode)
        assert test(rows)
        assert not test(rows[1:]) and not test(rows[:1]+rows[2:])
        assert not test(rows[:-1]) and not test(rows+["CEMU_PPC_TRAP_TAKEN"])
        assert not test(rows[:-1]+["The title terminated the process by calling coreinit.exit(1)"])
        assert not test(rows[:2]+[rows[-1]]+rows[2:-1])
    print("KODI_VPAD_TOUCH_CEMU_CLASSIFIER_SELF_TEST_PASS")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for n in ("package","artifact","output","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):parser.add_argument("--"+n,type=Path)
    parser.add_argument("--mode",choices=("jit","interp"))
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof,a.mode)):parser.error("specificare input immutabili")
    verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),BUILD_RUN,SOURCE,ARTIFACT_ID,"wiiu-kodi-vpad-touch-gate",ZIP_SHA)
    verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_SOURCE,PROVIDER_ARTIFACT,"cemu-trap-experiment-package",PROVIDER_ZIP)
    if launcher.verify_patched_package(a.package)!=(PACKAGE_SHA,PACKAGE_MANIFEST):raise ValueError("Provider non corrispondente")
    verify_deps(json.loads(a.deps_proof.read_text()))
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    runtime=launcher.run_guest(a.package,rpx,a.output,a.mode,180,done)
    log=runtime.pop("log")
    good=classify(log,a.mode) and runtime["cemu_sha256"]==PACKAGE_SHA and runtime["manifest_sha256"]==PACKAGE_MANIFEST and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0)
    result=dict(source=SOURCE,native_run=BUILD_RUN,native_artifact=ARTIFACT_ID,native_zip_sha256=ZIP_SHA,rpx_sha256=RPX_SHA,mode=a.mode,runtime=runtime,original_vpad_touch_guest_pass=bool(good),physical_display_verified=False,full_gui_control_verified=False,runtime_only_deps_verified=True,native_and_provider_external_provenance_verified=True)
    if good:
        rows=[l.split("[OSConsole] ",1)[1] for l in log.splitlines() if "[OSConsole] KODI_VPAD_TOUCH_NATIVE_" in l]
        diagnostics=oracle.parse_native(*rows)
        result.update(checks=22,logical_markers=27,original_recognizer_verified=True,synthetic_calibrated_tap_hold_pan_swipes_verified=True,hardware_touch_verified=False,guest_exit=0,observed_native_vpad_diagnostics=diagnostics)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
