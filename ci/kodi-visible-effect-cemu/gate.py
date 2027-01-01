#!/usr/bin/env python3
"""Gate tracker visible-effect originale, provider trap-only gia' verificato."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={CI/"cemu-verified-runtime/launcher.py":"eaade503baaf3d990787906730cbd9106c9706a8",
      CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
      CI.parent/"kodi-visible-effect-gate/tests/oracle.py":"3e33f1251464077e31b0cbcb23b0aa0fd41e5313"}
for path,want in PINS.items():
    raw=path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:raise ValueError("Oracolo modificato "+str(path))
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
spec=importlib.util.spec_from_file_location("visible_oracle",CI.parent/"kodi-visible-effect-gate/tests/oracle.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
SOURCE="27336f3b22f9d362285a0cc9db92b622ffc113a2"
BUILD_RUN=53131385396
ARTIFACT_ID=18397284049
ZIP_SHA="98819c1bb28fd8b6abf6328a85012238372a2833d27f2804c3906e94b0a01042"
RPX_SHA="c455ccacdc69c1e2003c94569570cb72c883dcfb26705dfcc9d0f2aa720107a3"
RPX_SIZE=112580
TITLE="ffffffff6f00156d"
PROVIDER_RUN=52970184854
PROVIDER_SOURCE="65b843537e458d2c490b1358cc0a4e088ce6e811"
PROVIDER_ARTIFACT=18332008992
PROVIDER_ZIP="6b74474614d3ebbb1a0b856f717fefca0108df96f40dee864b1e4ace0a91cae3"
PACKAGE_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
PACKAGE_MANIFEST="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
HASHES={
 "Kodi-GPL-2.0-or-later":"8c0e6fe8979268b2509827f052ef1a87d5e203a8ddc12abd7362abac0820cddd",
 "Kodi-LICENSE.md":"9d2396ef3e091d3b82bc84143e070700412984e8589513570f54e0675d1e8851",
 "SHA256SUMS":"7278821538f044e978e4f80d27aa92958544cfff54da50cbfaa3ff3ed0860ff5",
 "build.log":"01edbd4a6b2eef43b43d4a225416825598dfeed882d7b3b92274b7a7691c93c0",
 "format-report.txt":"9a5f15509985ddd526424907c5de88c59a59f834ab380a0aa2788230571ecde7",
 "gate.map":"37ad100e520ad0a34671113c4e7d46f06b266bdac29e2373d51a010774085ca3",
 "host.log":"29fb407f8d002038b8f93c282365d5a38735875fb32b5bb7500490aa8bb6bfae",
 "kodi-wiiu-visible-effect-gate.rpx":"c455ccacdc69c1e2003c94569570cb72c883dcfb26705dfcc9d0f2aa720107a3",
 "kodi-wiiu-visible-effect-gate.wuhb":"a829388e5b68d44ff5e00c76454a2c0439b6b16b6e8a3704e9e2f7de182144d8",
 "linked-symbols.txt":"a551c28240562d54d7862f6d366dd9322b526d530194965b07a7bea122d7a824",
 "source-commit.txt":"b8cfc31021e13ecaa370ecf6e4b9836267114d4d5f0d71e821c38c5e5a288820",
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
    p=artifact/"kodi-wiiu-visible-effect-gate.rpx";raw=p.read_bytes()
    if len(raw)!=RPX_SIZE or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX non corrispondente")
    for name,want in HASHES.items():
        f=artifact/name
        if not f.is_file() or f.is_symlink() or sha(f)!=want:raise ValueError("Prova nativa non corrispondente "+name)
    if (artifact/"source-commit.txt").read_text()!=SOURCE+"\n":raise ValueError("Commit della prova non corrispondente")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:raise ValueError("Manifesto RPX non corrispondente")
    if not oracle.verify((artifact/"host.log").read_text()):raise ValueError("Oracolo host originale fallito")
    build=(artifact/"build.log").read_text()
    for x in ("KODI_VISIBLE_ORACLE_SELF_TEST_PASS markers=37 known_defects=2 negative=76","KODI_VISIBLE_ORACLE_HOST_PASS"):
        if x not in build:raise ValueError("Prova build mancante "+x)
    nm=(artifact/"linked-symbols.txt").read_text()
    for x in ("CAnimation::Animate","CAnimation::RenderAnimation","CAnimation::CreateFader","CAnimation::operator=","CAnimation::ApplyAnimation","CScroller::ScrollTo","CScroller::Update","CAnimEffect::Calculate","CFadeEffect::ApplyEffect","UTILS::COLOR::ConvertToFloats"):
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
    success=[i for i,l in enumerate(rows) if "[OSConsole] KODI_VISIBLE_PASS" in l]
    exits=[(i,l) for i,l in enumerate(rows) if "The title terminated the process by calling coreinit.exit(" in l]
    title=[i for i,l in enumerate(rows) if "Generated placeholder TitleId: " in l and l.endswith(TITLE)]
    start=[i for i,l in enumerate(rows) if "[OSConsole] KODI_VISIBLE_START " in l]
    return (oracle.verify(log,guest=True) and len(success)==len(exits)==len(title)==len(start)==1 and title[0]<start[0]<success[0]<exits[0][0] and exits[0][1].endswith("coreinit.exit(0)") and launcher.mode_verified(log,mode,lambda l:"KODI_VISIBLE_START " in l) and "CEMU_PPC_TRAP_TAKEN" not in log)
def done(log):
    return any(s in log for s in ("[OSConsole] KODI_VISIBLE_PASS","[OSConsole] KODI_VISIBLE_FAIL")) and "The title terminated the process by calling coreinit.exit(" in log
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
    print("KODI_VISIBLE_CEMU_CLASSIFIER_SELF_TEST_PASS")
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    for n in ("package","artifact","output","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):parser.add_argument("--"+n,type=Path)
    parser.add_argument("--mode",choices=("jit","interp"))
    a=parser.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof,a.mode)):parser.error("specificare input immutabili")
    verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),BUILD_RUN,SOURCE,ARTIFACT_ID,"wiiu-kodi-visible-effect-gate",ZIP_SHA)
    verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_SOURCE,PROVIDER_ARTIFACT,"cemu-trap-experiment-package",PROVIDER_ZIP)
    if launcher.verify_patched_package(a.package)!=(PACKAGE_SHA,PACKAGE_MANIFEST):raise ValueError("Provider non corrispondente")
    verify_deps(json.loads(a.deps_proof.read_text()))
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    runtime=launcher.run_guest(a.package,rpx,a.output,a.mode,180,done)
    log=runtime.pop("log")
    good=classify(log,a.mode) and runtime["cemu_sha256"]==PACKAGE_SHA and runtime["manifest_sha256"]==PACKAGE_MANIFEST and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (runtime["host_stopped_by_harness"] or runtime["host_process_rc"]==0)
    result=dict(source=SOURCE,native_run=BUILD_RUN,native_artifact=ARTIFACT_ID,native_zip_sha256=ZIP_SHA,rpx_sha256=RPX_SHA,mode=a.mode,runtime=runtime,original_visible_effect_guest_pass=bool(good),physical_display_verified=False,full_gui_control_verified=False,runtime_only_deps_verified=True,native_and_provider_external_provenance_verified=True)
    if good:result.update(checks=32,logical_markers=37,known_original_defects_reproduced=2,programmatic_fade_and_scroller_verified=True,quad_fixed=False,xml_effects_verified=False,dynamic_conditions_verified=False,guest_exit=0)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if good else 1)
if __name__=="__main__":main()
