#!/usr/bin/env python3
"""Gate reale CDVDVideoCodecFFmpeg Dispose PPC, oracolo host/guest originale e provider Cemu sperimentale verificato."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-dispose-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="0bcb379389bcbb98250906610a62afe57f88e6d6144cd39c9ab4505d9bc6ace6":
    raise ValueError("Oracolo iconv originale non corrispondente")
spec=importlib.util.spec_from_file_location("dispose_original_oracle",ORACLE)
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
SOURCE="6f592745bd0ee70f67a3b3a9434e3216c1e28edb"
RPX_SHA="b4bca9f6c080ad8347cfccb1a83d439b5e0df8182723772672246ed43a99708f"
RPX_BYTES=1787154
HOST_LOG_SHA="70336c9d77ce8f1fdee5d2ef20b761cf7b575f68801a133a6ad800fda916eaef"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_artifact(artifact,host):
    p=artifact/"kodi-wiiu-dispose-gate.rpx"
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
        if sha(folder/"dispose-source-proof.txt")!="15c44754516ef686ccf6f7cc54a87d2a95cd63e7361e655e12e9b69966646142" or sha(folder/"clog-source-proof.txt")!="5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a":
            raise ValueError("Sorgenti originali non corrispondenti")
    if sha(artifact/"log/log-deps-identity.txt")!="7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7" or sha(artifact/"log/installed.sha256")!="f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48":
        raise ValueError("Dipendenze originali logging non corrispondenti")
    if sha(artifact/"ffmpeg/ffmpeg-identity.txt")!="88121889a2b4af2a71b6a083f19c7c5066e37321ec5dac9c663b44641a6a43f5" or sha(artifact/"ffmpeg/installed.sha256")!="f9c3eefc8711675913406f9afdb4957970ccc9196ddd92c40b3418a470b459eb":
        raise ValueError("Prefisso originale FFmpeg non corrispondente")
    host_manifest=(host/"ffmpeg-host-sha256.txt").read_text()
    for digest in ("0201cee7491067725034f706674b38ef46d8611c08850e4602dae2050e6610f7","3da0121116b67a97c6b4647562f603794780a7ba918f04d01ca820d993bec044","b92d87794278025ead1a1ce15353a5dbfccc85cee93693553839bccddd585f9f","7c1eb984dc113d59c2f4b704f987328208c71f8d042042c85fe2846cc5dd46a7"):
        if digest not in host_manifest:raise ValueError("Archivio host FFmpeg non corrispondente")
    for folder,file in ((artifact,"linked-symbols.txt"),(host,"dispose-host-symbols.txt")):
        text=(folder/file).read_text()
        if any(x in text for x in ("CreateUUID","CSettingsComponent","GetAdvancedSettings")) or any(x not in text for x in ("CDVDVideoCodecFFmpeg::Dispose()","CDVDVideoCodecFFmpeg::FilterClose()","avcodec_open2","avcodec_free_context","av_frame_free","av_buffer_create","av_buffer_get_ref_count","avfilter_graph_free","av_buffersrc_add_frame_flags")):
            raise ValueError("Collegamento originale non corrispondente")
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
    # Il logger spdlog/console Wii U usa il livello minuscolo; il payload resta esatto.
    def error_payload(x):
        token="error <general>: "
        start=x.lower().find(token)
        return x[start+len(token):] if start>=0 else None
    errors=[error_payload(x) for x in raw if error_payload(x) is not None]
    ok=ok and not errors
    ok=ok and len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith("coreinit.exit(0)")
    return {"ok":ok,"markers":markers,"errors":errors,"guest_exit":[x[1] for x in exits]}

def self_test():
    assert oracle.classify("\n".join(oracle.EXPECTED))[0]
    expected=oracle.EXPECTED
    def log(lines):return "\n".join("[OSConsole] "+x for x in lines)+"\nThe title terminated the process by calling coreinit.exit(0)"
    assert classify_guest(log(expected))["ok"]
    assert not classify_guest(log(expected).replace("exit(0)","exit(1)"))["ok"]
    assert not classify_guest(log(expected).split("The title terminated")[0])["ok"]
    for level in ("ERROR","error"):
        assert not classify_guest(log(expected[:2]+["2027-01-01 00:00:00.001 T:12 "+level+" <general>: unexpected"]+expected[2:]))["ok"]
    for i in range(len(expected)):
        assert not classify_guest(log(expected[:i]+expected[i+1:]))["ok"]
        assert not classify_guest(log(expected[:i]+[expected[i]]+expected[i:]))["ok"]
    print("KODI_WIIU_DISPOSE_PATCHED_CLASSIFIER_SELF_TEST_PASS")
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
    result["status"]="GUEST_DISPOSE_PASS" if result["ok"] else "GUEST_DISPOSE_FAIL"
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
