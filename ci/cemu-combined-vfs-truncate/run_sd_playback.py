#!/usr/bin/env python3
"""Nuovo RPX con predicati equivalenti, provider SD già qualificato e oracolo storico."""
import argparse,hashlib,importlib.util,json,os,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={
    CI/"cemu-sd-experiment"/"verify_sd_package.py":"92dfec3196c32b1486062f0860e24d986ada53f3",
    CI/"cemu-verified-runtime"/"launcher.py":"377ce16919dbc5c7e5fe3faf7d8e4f359574fc42",
    CI/"cemu-verified-runtime"/"install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
    CI/"kodi-local-file-playback-patched"/"run.py":"865537dfdaf9100d788d216c046cd5d4d697ea54",
}
CEMU_SHA=""
MANIFEST_SHA=""
SOURCE="46a3a550284e2b14c7231b7123435606fa4e29dd"
RPX_SHA="a1e14ac64bfd5102afb7041a6b4aa458d8e0c91f00acd381679d639497e3d084"
RPX_BYTES=1375085
HOST_LOG_SHA="276bf635f78c48c44fd2c768332343ad3d25c31ddb5e489b8ae17d7d7f489db4"
BOUNDS_SOURCE_SHA="74c42d34145f9c6ed5a19d5e170822f23a2a5bb201d2a1cd85e83c2633600186"
BOUNDS_HOST_SHA="d22c89cf70c9fc00819c5cffc5a7ecc42b876880f681c8383af66df9c129d00a"
DISASM_SHA="fbf5687adb51f465ae8ca145c694a32a812ac12587b615dde5d75ccf33925852"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    raw=p.read_bytes()
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def validate_pins():
    for path,expected in PINS.items():
        if blob(path)!=expected:raise ValueError("Sorgente verificatore/oracolo inattesa: "+str(path))
def verify_provider(package):
    from verify_combined_package import verify
    actual=verify(package)
    if actual!=(CEMU_SHA,MANIFEST_SHA):raise ValueError("Provider SD esterno non corrispondente")
    return actual
def verify_bounds(artifact,host):
    if sha(artifact/"packet-bounds-source-proof.txt")!=BOUNDS_SOURCE_SHA or sha(host/"packet-bounds-source-proof.txt")!=BOUNDS_SOURCE_SHA:
        raise ValueError("Sorgente predicati non corrispondente")
    if sha(host/"packet-bounds-host.log")!=BOUNDS_HOST_SHA or (host/"packet-bounds-host.log").read_text().splitlines()!=["KODI_PACKET_BOUNDS_ORACLE_PASS checks=101066"]:
        raise ValueError("Oracle matematico host non corrispondente")
    if sha(artifact/"packet-input-disassembly.txt")!=DISASM_SHA:
        raise ValueError("Disassembly PPC non corrispondente")
def run(a):
    validate_pins();verify_provider(a.package)
    if a.install_only:
        # Stesse 43 DT_NEEDED verificate indipendentemente sul package SD;
        # il verificatore runtime non cambia, soltanto i due pin esterni.
        sys.path.insert(0,str(CI/"cemu-verified-runtime"))
        import install_runtime_deps as deps
        deps.CEMU_SHA=CEMU_SHA;deps.MANIFEST_SHA=MANIFEST_SHA
        sys.argv=[str(CI/"cemu-verified-runtime"/"install_runtime_deps.py"),"--package",str(a.package),"--output",str(a.output)]
        deps.main()
        return True
    if not all((a.artifact,a.host,a.mode)):raise ValueError("Specificare artefatti e modalità")
    verify_bounds(a.artifact,a.host)
    sys.path.insert(0,str(CI/"cemu-verified-runtime"))
    import launcher
    launcher.verify_patched_package=verify_provider
    launcher.CEMU_SHA=CEMU_SHA;launcher.MANIFEST_SHA=MANIFEST_SHA
    spec=importlib.util.spec_from_file_location("strict_sd",CI/"kodi-local-file-playback-patched"/"run.py")
    strict=importlib.util.module_from_spec(spec);spec.loader.exec_module(strict)
    strict.SOURCE=SOURCE;strict.RPX_SHA=RPX_SHA;strict.RPX_BYTES=RPX_BYTES;strict.HOST_LOG_SHA=HOST_LOG_SHA
    strict.self_test()
    strict.verify_artifact(a.artifact.resolve(),a.host.resolve())
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/"packet-bounds-proof.json").write_text(json.dumps(dict(source=SOURCE,rpx_sha256=RPX_SHA,
        bounds_source_sha256=BOUNDS_SOURCE_SHA,bounds_host_sha256=BOUNDS_HOST_SHA,disasm_sha256=DISASM_SHA,
        host_checks=101066,native_precheck_runs_before_mount=True,provider_run=a.provider_run,
        cemu_sha256=CEMU_SHA,manifest_sha256=MANIFEST_SHA,mode=a.mode),indent=2))
    args=argparse.Namespace(package=a.package,artifact=a.artifact,host=a.host,
        cemu_sha=CEMU_SHA,manifest_sha=MANIFEST_SHA,mode=a.mode,output=a.output,seconds=600 if a.mode=="interp" else 180)
    ok=strict.run(args)
    # Aggiunge diagnostica senza modificare il criterio dell'oracolo originale.
    log=(a.output/"cemu-log.txt").read_text(errors="replace")
    extra=[x for x in (a.output/"host-console.log").read_text(errors="replace").splitlines()
           if ("fsunmount" in x.lower() or "fsaunmount" in x.lower()) and any(y in x.lower() for y in ("unsupported","unimplemented","unknown","missing"))]
    result=json.loads((a.output/"summary.json").read_text())
    result["failure_diagnostics"]=[x for x in log.splitlines() if "[OSConsole] KODI_WIIU_LOCAL_FILE_DIAG " in x]
    result["provider_console_unsupported"]=extra
    if extra:result.update(ok=False,status="GUEST_LOCAL_FILE_PLAYBACK_FAIL")
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    return ok and not extra
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--install-only",action="store_true")
    p.add_argument("--binary-sha",required=True);p.add_argument("--manifest-sha",required=True);p.add_argument("--provider-run",type=int,required=True)
    p.add_argument("--package",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--artifact",type=Path);p.add_argument("--host",type=Path);p.add_argument("--mode",choices=["jit","interp"])
    a=p.parse_args()
    global CEMU_SHA,MANIFEST_SHA
    if not all(re.fullmatch(r"[0-9a-f]{64}",v) for v in (a.binary_sha,a.manifest_sha)) or str(a.provider_run)!=os.environ.get("GITHUB_RUN_ID"):raise ValueError("Pin provider della stessa build richiesto")
    CEMU_SHA,MANIFEST_SHA=a.binary_sha,a.manifest_sha
    raise SystemExit(0 if run(a) else 1)
if __name__=="__main__":main()
