#!/usr/bin/env python3
"""Provider isolato della stessa build, guest RPX immutabili e oracoli non rilassati."""
import argparse,hashlib,importlib.util,json,os,re,sys
from pathlib import Path
from verify_sd_package import verify
from remount_oracle import classify,self_test,unsupported
CI=Path(__file__).resolve().parents[1]
PINS={
    CI/"cemu-verified-runtime"/"launcher.py":"377ce16919dbc5c7e5fe3faf7d8e4f359574fc42",
    CI/"kodi-local-file-playback-patched"/"run.py":"865537dfdaf9100d788d216c046cd5d4d697ea54",
}
REMOUNT_SOURCE="aa6acfaac3f484d3876fe995bb55a77c8d7c1dc5"
REMOUNT_SHA="3853a9a75c4b9304fd1c3af04d1409ed51837365bbf324fb3cb73505ce3bc915"
REMOUNT_BYTES=55258
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    raw=p.read_bytes()
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def verify_remount(artifact):
    rpx=artifact/"cemu-sd-remount-gate.rpx";raw=rpx.read_bytes()
    if len(raw)!=REMOUNT_BYTES or raw[:6]!=b"\x7fELF\x01\x02" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(rpx)!=REMOUNT_SHA:
        raise ValueError("RPX remount non corrispondente")
    if (artifact/"source-commit.txt").read_text().splitlines()!=[REMOUNT_SOURCE]:
        raise ValueError("Sorgente remount non corrispondente")
    for n,h in {"SHA256SUMS":"f87e278892167a447f42c11882be946a1c03ad2c232b11ba10a5576786be138b",
        "wut-version.txt":"1be43ff780ab37ca9a08484b6cdf32b6e64b1a005b466cd95282d48a018746f8",
        "wut-header-proof.txt":"f24989a55c12e010f3e12e4aa5ec6c4bc8ea3f1ec2e62e68de7e05fc55c8c4a1",
        "target-elf.txt":"7ed8a2bc5fbd5c191edd78cee52f1350e0618d477076c6e34ea3045365d0b905",
        "linked-symbols.txt":"9c8454d2248cd6760113dbab5aed9c039a9ec95693b4dbb0204341806f4c2aee",
        "sd-fixtures.sha256":"5bd6d455d8ac8819b0fd24eb39c79a7f1623833596d4aaa494bf7b1b0dc4c822"}.items():
        if sha(artifact/n)!=h:raise ValueError("Prova remount non corrispondente: "+n)
    return rpx
def run_remount(a,launcher):
    rpx=verify_remount(a.artifact)
    outcome=launcher.run_guest(a.package,rpx,a.output,a.mode,120,
        lambda log:classify(log)["guest_terminal"],sd_content=a.artifact/"sd-fixtures")
    log=outcome["log"];host=(a.output/"host-console.log").read_text(errors="replace")
    result=classify(log,host)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:"[OSConsole] CEMU_SD_REMOUNT_" in line)
    stopped=outcome["host_stopped_by_harness"];reason=outcome["harness_reason"];rc=outcome["host_process_rc"]
    guest_ok=result["ok"]
    natural=reason=="EMULATOR_EXITED" and not stopped
    cleanup=reason=="GUEST_TERMINAL" and stopped and guest_ok
    if outcome["cemu_sha256"]!=a.binary_sha or outcome["manifest_sha256"]!=a.manifest_sha:raise ValueError("Provider effettivo non corrispondente")
    result.update(mode=a.mode,mode_verified=mode_ok,harness_reason=reason,
        host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=guest_ok,
        host_natural_exit=natural,host_cleanup_after_guest_exit=cleanup,
        rpx_sha256=REMOUNT_SHA,source=REMOUNT_SOURCE,cemu_sha256=outcome["cemu_sha256"],
        manifest_sha256=outcome["manifest_sha256"],ok=guest_ok and mode_ok and rc==0 and (natural or cleanup))
    result["status"]="GUEST_SD_REMOUNT_PASS" if result["ok"] else "GUEST_SD_REMOUNT_FAIL"
    (a.output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["ok"]
def run_playback(a,launcher):
    if a.mode!="interp" or a.host is None:raise ValueError("Regression playback originale solo interprete (JIT precedente inconclusivo)")
    spec=importlib.util.spec_from_file_location("original_sd",CI/"kodi-local-file-playback-patched/run.py")
    strict=importlib.util.module_from_spec(spec);spec.loader.exec_module(strict)
    strict.self_test()
    launcher.CEMU_SHA=a.binary_sha;launcher.MANIFEST_SHA=a.manifest_sha
    # Riusa il verificatore e l'oracolo originale invariato; il solo provider cambia in questo processo, non globalmente sul runner.
    strict_args=argparse.Namespace(package=a.package,artifact=a.artifact,host=a.host,
        cemu_sha=a.binary_sha,manifest_sha=a.manifest_sha,mode=a.mode,output=a.output,seconds=600)
    ok=strict.run(strict_args)
    extra=unsupported((a.output/"host-console.log").read_text(errors="replace"))
    if extra:
        result=json.loads((a.output/"summary.json").read_text());result.update(ok=False,status="GUEST_LOCAL_FILE_PLAYBACK_FAIL",provider_console_unsupported=extra)
        (a.output/"summary.json").write_text(json.dumps(result,indent=2))
    return ok and not extra
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--case",choices=["remount","playback"]);p.add_argument("--mode",choices=["jit","interp"])
    p.add_argument("--package",type=Path);p.add_argument("--artifact",type=Path);p.add_argument("--host",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--binary-sha");p.add_argument("--manifest-sha")
    p.add_argument("--provider-run",type=int)
    a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.case,a.mode,a.package,a.artifact,a.output,a.binary_sha,a.manifest_sha,a.provider_run)):
        p.error("specificare tutti pin e directory")
    for path,expected in PINS.items():
        if blob(path)!=expected:raise ValueError("Launcher/oracolo originale modificato: "+str(path))
    if not all(re.fullmatch(r"[0-9a-f]{64}",v) for v in (a.binary_sha,a.manifest_sha)):
        raise ValueError("SHA provider non validi")
    if str(a.provider_run)!=os.environ.get("GITHUB_RUN_ID"):raise ValueError("Il provider deve provenire dalla stessa build")
    expected=(a.binary_sha,a.manifest_sha)
    def verify_candidate(package):
        actual=verify(package)
        if actual!=expected:raise ValueError("Package non corrisponde alla build")
        return actual
    verify_candidate(a.package)
    sys.path.insert(0,str(CI/"cemu-verified-runtime"))
    import launcher
    launcher.verify_patched_package=verify_candidate
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/"provider-proof.json").write_text(json.dumps(dict(experiment="trap+clear+sd-unmount",
        provider_run=a.provider_run,binary_sha256=a.binary_sha,manifest_sha256=a.manifest_sha,
        launcher_blob=PINS[CI/"cemu-verified-runtime"/"launcher.py"],fs_original_blob="0fc8912f290518c83a9514b4748a73071d36c40c",fs_patched_blob="59b3c602a58f490b73e4797ac9cbc0e2ec9ef526",case=a.case,mode=a.mode),indent=2))
    raise SystemExit(0 if (run_remount(a,launcher) if a.case=="remount" else run_playback(a,launcher)) else 1)
if __name__=="__main__":main()
