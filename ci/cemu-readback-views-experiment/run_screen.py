#!/usr/bin/env python3
"""Replay the exact verified original Screen RPX on the same-workflow provider."""
import argparse,hashlib,importlib.util,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from verify_views_package import verify
import os,re
CI=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser()
    for x in ("package","artifact","output","native-run","native-artifacts","oracle-root"):parser.add_argument("--"+x,type=Path,required=True)
    parser.add_argument("--binary-sha",required=True);parser.add_argument("--manifest-sha",required=True);parser.add_argument("--provider-run",type=int,required=True)
    a=parser.parse_args()
    root=a.oracle_root.resolve()
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!="9a4c30e609e53c287b1bb050833451e190ea5210":raise ValueError("Checkout storico non corrispondente")
    P=root/"ci/gl-image-ui-verified/gate.py";raw=P.read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!="46662e2fd619d08d47fa23ae758205b6fa0b367e":raise ValueError("Oracolo Screen modificato")
    if not all(re.fullmatch(r"[0-9a-f]{64}",v) for v in (a.binary_sha,a.manifest_sha)) or str(a.provider_run)!=os.environ.get("GITHUB_RUN_ID"):raise ValueError("Pin provider della stessa build richiesto")
    expected=(a.binary_sha,a.manifest_sha)
    def verify_candidate(package):
        actual=verify(package)
        if actual!=expected:raise ValueError("Package non corrispondente alla stessa build")
        return actual
    verify_candidate(a.package)
    spec=importlib.util.spec_from_file_location("screen_strict",P)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    m.self_test()
    m.verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),m.NATIVE_RUN,m.SOURCE,m.NATIVE_ARTIFACT,"wiiu-gl-gate",m.NATIVE_ZIP)
    rpx=m.verify_artifact(a.artifact)
    m.launcher.verify_patched_package=verify_candidate
    a.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="screen-readback-regression-") as tmp:
        target=Path(tmp)/"code"/rpx.name;target.parent.mkdir()
        shutil.copyfile(rpx,target);shutil.copytree(a.artifact/"content",Path(tmp)/"content")
        if m.gl.gate.hash_file(target)!=m.RPX_SHA:raise ValueError("RPX copy mismatch")
        m.verify_content(Path(tmp)/"content",a.artifact/"local-bundle/fixtures.sha256")
        def done(log):return bool(m.gl.classify(log)["terminal"])
        runtime=m.launcher.run_guest(a.package,target,a.output,"interp",900,done,capture=True)
    log=runtime.pop("log")
    checks=dict(core=m.gl.classify(log)["status"]=="GUEST_CORE_PASS",
        mode=m.legacy.verify_mode(log) and m.launcher.mode_verified(log,"interp",lambda line:"KODI_GL_CONTEXT " in line),
        title=("Generated placeholder TitleId: "+m.TITLE) in log, clip=m.legacy.verify_clip(log),
        shader=m.legacy.verify_shader_class(log),original_shader=m.legacy.verify_real_shader(log),
        texture=m.legacy.verify_texture(log),edge=m.verify_edge(log),batch=m.strict.verify_batch(log),
        render=m.strict.verify_render(log),bundle=m.verify_bundle(log),manager=m.verify_gui_manager(log),
        control=m.verify_gui_control(log),image=m.verify_image_ui(log),trap="CEMU_PPC_TRAP_TAKEN" not in log,
        host=runtime["host_process_rc"]==0 and runtime["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED"),
        same_provider=(runtime["cemu_sha256"],runtime["manifest_sha256"])==expected)
    result=dict(ok=all(checks.values()),checks=checks,provider_run=a.provider_run,native_run=m.NATIVE_RUN,
        rpx_sha256=m.RPX_SHA,physical_display_verified=False,**runtime)
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    raise SystemExit(0 if result["ok"] else 1)
if __name__=="__main__":main()
