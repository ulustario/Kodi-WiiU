#!/usr/bin/env python3
"""Gate reale CDVDStreamInfo PPC, oracolo host/guest originale e provider Cemu sperimentale verificato."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-streaminfo-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="2f73dcc530e5439d6a4bf06c2cdb49dfd54551ac69a08f06b2bf5e2406cbb191":
    raise ValueError("Oracolo StreamInfo originale non corrispondente")
spec=importlib.util.spec_from_file_location("streaminfo_original_oracle",ORACLE)
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
SOURCE="b0336abf56de1a3a614a14ec4da9e66cb516bf6c"
RPX_SHA="adcbe980f5efdf757b4610c9f2ccf50139c9a83d1e5603ee746aafd35673e9ea"
RPX_BYTES=150111
HOST_LOG_SHA="b3589ed9bde70bbc242e1028eb66abe133b269f4cdccb532a0177d4fb7d205fd"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_artifact(artifact,host):
    p=artifact/"kodi-wiiu-streaminfo-gate.rpx"
    data=p.read_bytes()
    if len(data)!=RPX_BYTES or data[:6]!=b"\x7fELF\x01\x02" or data[16:20]!=b"\xfe\x01\x00\x14":
        raise ValueError("RPX non corrispondente a formato/dimensione fissati")
    if hashlib.sha256(data).hexdigest()!=RPX_SHA:
        raise ValueError("RPX SHA256 diverso dal pin esterno")
    if (artifact/"source-commit.txt").read_text().splitlines()!=[SOURCE]:
        raise ValueError("Commit sorgente diverso dal pin esterno")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:
        raise ValueError("Manifest RPX incoerente")
    if sha(host/"host.log")!=HOST_LOG_SHA or not oracle.classify((host/"host.log").read_text())[0]:
        raise ValueError("Prova host reale non corrispondente")
    for folder in (artifact,host):
        if sha(folder/"streaminfo-source-proof.txt")!="7a7ebeb96b4025de1d1a16a56d1c5bcb04267e63e86914d247715c6b4dce0fa7":raise ValueError("Sorgente StreamInfo non corrispondente")
    for folder in (artifact,host/"extradata-baseline"):
        if sha(folder/"extradata-source-proof.txt")!="90669900660f4fb658b6ee305faa4648a716b81594a546129dbbd751079f1809":
            raise ValueError("Sorgenti originali non corrispondenti")
    if sha(artifact/"ffmpeg/ffmpeg-identity.txt")!="88121889a2b4af2a71b6a083f19c7c5066e37321ec5dac9c663b44641a6a43f5" or sha(artifact/"ffmpeg/installed.sha256")!="f9c3eefc8711675913406f9afdb4957970ccc9196ddd92c40b3418a470b459eb":
        raise ValueError("Prefisso FFmpeg originale non corrispondente")
    manifest=(artifact/"ffmpeg/installed.sha256").read_text().splitlines()
    for entry in ("fc592d9f04c2285d4e65d58ff476d656bfc445ecb3cb74290537f00d845a45ae  lib/libavutil.a","282ffd9ec176834681dceb87cb05da0f4217c072ea3e8770ff7f3b6106bf3f54  include/libavcodec/defs.h"):
        if entry not in manifest:raise ValueError("Archivio o header FFmpeg target non corrispondente")
    host_manifest=(host/"extradata-baseline/ffmpeg-host-sha256.txt").read_text()
    for digest in ("7f03bade09c359a8f9b5b421991a100652e450d04f18c6198ea5163b0855b478","282ffd9ec176834681dceb87cb05da0f4217c072ea3e8770ff7f3b6106bf3f54"):
        if digest not in host_manifest:raise ValueError("Archivio o header FFmpeg host non corrispondente")
    for folder,file in ((artifact,"linked-symbols.txt"),(host,"streaminfo-host-symbols.txt")):
        text=(folder/file).read_text()
        if any(x not in text for x in ("CDVDStreamInfo::Assign(","CDVDStreamInfo::Equal(","FFmpegExtraData::operator=(","CDVDStreamInfo::Clear()"," T av_mallocz"," T av_free")):
            raise ValueError("Simboli originali non collegati")
    return p

def classify_guest(log):
    raw=[];exits=[];terminal=[]
    for i,line in enumerate(log.splitlines()):
        if "The title terminated the process by calling coreinit.exit(" in line:exits.append((i,line))
        if "[OSConsole] " not in line:continue
        value=line.split("[OSConsole] ",1)[1].strip()
        raw.append(value)
        if value==oracle.EXPECTED[-1]:terminal.append(i)
    ok,markers=oracle.classify("\n".join(raw))
    ok=ok and len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith("coreinit.exit(0)")
    return {"ok":ok,"markers":markers,"guest_exit":[x[1] for x in exits]}

def self_test():
    assert oracle.classify("\n".join(oracle.EXPECTED))[0]
    def raw(x):
        if x.startswith("error<"):
            level,payload=x.split(">:",1)
            return "2027-01-01 00:00:00.001 T:12 ERROR <"+level.split("<",1)[1]+">: "+payload
        return x
    def log(lines):return "\n".join("[OSConsole] "+raw(x) for x in lines)+"\nThe title terminated the process by calling coreinit.exit(0)"
    assert classify_guest(log(oracle.EXPECTED))["ok"]
    assert not classify_guest(log(oracle.EXPECTED).replace("exit(0)","exit(1)"))["ok"]
    assert not classify_guest(log(oracle.EXPECTED).split("The title terminated")[0])["ok"]
    for i in range(len(oracle.EXPECTED)):
        assert not classify_guest(log(oracle.EXPECTED[:i]+oracle.EXPECTED[i+1:]))["ok"]
        assert not classify_guest(log(oracle.EXPECTED[:i]+[oracle.EXPECTED[i]]+oracle.EXPECTED[i:]))["ok"]
    print("KODI_WIIU_STREAMINFO_PATCHED_CLASSIFIER_SELF_TEST_PASS")
def run(a):
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError("Pin esterno provider non corrispondente")
    rpx=verify_artifact(a.artifact.resolve(),a.host.resolve())
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps(dict(cemu_sha256=a.cemu_sha,
        manifest_sha256=a.manifest_sha,rpx_sha256=RPX_SHA,source=SOURCE,mode=a.mode,
        actual_host_log_sha256=HOST_LOG_SHA,oracle_sha256=sha(ORACLE)),indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,lambda log: classify_guest(log)["ok"])
    log=outcome["log"]
    result=classify_guest(log)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:"[OSConsole] KODI_" in line)
    trap=[l for l in log.splitlines() if "CEMU_PPC_TRAP_TAKEN HLE" in l]
    reason=outcome["harness_reason"];stopped=outcome["host_stopped_by_harness"];rc=outcome["host_process_rc"]
    result.update(mode=a.mode,mode_verified=mode_ok,trap_diagnostics=trap,
        harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,
        rpx_sha256=RPX_SHA,cemu_sha256=outcome["cemu_sha256"],
        manifest_sha256=outcome["manifest_sha256"],source=SOURCE,
        actual_host_log_sha256=HOST_LOG_SHA)
    # coreinit.exit(0) termina il guest, non necessariamente la GUI Cemu.
    # Il launcher puo chiudere il provider soltanto dopo l\x27oracolo guest completo.
    result["guest_exit_verified"]=result["ok"]
    result["host_natural_exit"]=reason=="EMULATOR_EXITED" and not stopped
    result["host_cleanup_after_guest_exit"]=reason=="GUEST_TERMINAL" and result["guest_exit_verified"] and stopped
    lifecycle_ok=(reason=="GUEST_TERMINAL" or result["host_natural_exit"]) and rc==0
    result["ok"]=result["guest_exit_verified"] and mode_ok and not trap and lifecycle_ok
    result["status"]="GUEST_STREAMINFO_PASS" if result["ok"] else "GUEST_STREAMINFO_FAIL"
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["ok"]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--package",type=Path);p.add_argument("--artifact",type=Path);p.add_argument("--host",type=Path)
    p.add_argument("--cemu-sha");p.add_argument("--manifest-sha")
    p.add_argument("--mode",choices=["jit","interp"]);p.add_argument("--output",type=Path)
    p.add_argument("--seconds",type=int,choices=range(30,601))
    a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.host,a.cemu_sha,a.manifest_sha,a.mode,a.output,a.seconds)):
        p.error("specificare tutti i pin e directory")
    raise SystemExit(0 if run(a) else 1)
if __name__=="__main__":
    main()
