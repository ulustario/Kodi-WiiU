#!/usr/bin/env python3
"""Gate reale CDVDVideoCodecFFmpeg Metadata PPC, oracolo host/guest originale e provider Cemu sperimentale verificato."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-metadata-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="a557d5b0a30b5dfee96e2e4ee255fb6967da630985cab2f651f8f13e3596f254":
    raise ValueError("Oracolo metadata originale non corrispondente")
spec=importlib.util.spec_from_file_location("metadata_original_oracle",ORACLE)
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
SOURCE="aff98d26642df442e4edea6a608f4c6c403b3336"
RPX_SHA="a444a6704cfda99c5a50e4453d29b1750ec461b6107356441d13f853e607bc96"
RPX_BYTES=1517760
HOST_LOG_SHA="626e9496e5a6ecb196ff7f2806e4f5a919ac227f49adb3aa26e42b6fa50bf726"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_artifact(artifact,host):
    p=artifact/"kodi-wiiu-metadata-gate.rpx"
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
        if sha(folder/"metadata-source-proof.txt")!="8a80e58b0010834a2f8d7e570361874163263781ed3709ecb0e05a7c99a2f6dc" or sha(folder/"critical-source-proof.txt")!="b4c1e55354f74cee9a4e564b9afbaecaa2ffb36cb898f1915eddf64005c5fb2a" or sha(folder/"clog-source-proof.txt")!="5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a":
            raise ValueError("Sorgenti originali non corrispondenti")
    if sha(artifact/"log/log-deps-identity.txt")!="7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7" or sha(artifact/"log/installed.sha256")!="f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48":
        raise ValueError("Dipendenze originali logging non corrispondenti")
    if sha(artifact/"ffmpeg/ffmpeg-identity.txt")!="88121889a2b4af2a71b6a083f19c7c5066e37321ec5dac9c663b44641a6a43f5" or sha(artifact/"ffmpeg/installed.sha256")!="f9c3eefc8711675913406f9afdb4957970ccc9196ddd92c40b3418a470b459eb":
        raise ValueError("Prefisso originale FFmpeg non corrispondente")
    if sha(artifact/"target-preprocessor.txt")!="f5e86f5f72a4fb237f7b31159bd6adfa4f882fe36f4f5dee881ab314604128e3" or sha(artifact/"wut-provider.sha256")!="8c8dcd384e4beb79f5e4d5c966eea4c5934f430261cffc5a391bf4e55bcce493":raise ValueError("OSMutex provider proof mismatch")
    host_manifest=(host/"ffmpeg-host-sha256.txt").read_text()
    for digest in ("670210e56369d7bce7ccdb328f0347c09e90b68085f95ed84f825e1842fd293f","f0a2847c83dd71b99d0d3246bbd548e57e29d1970f251563125150db55c4ddf7","99b230047e66bfef632df3a760f3bd4a07e341367673e0e8e5e05eb59ca750c9","3230fc3987b746ba3d8f25ad3f5445a63d14a801c5c8765d699c8e7e06fcd5e6"):
        if digest not in host_manifest:raise ValueError("Archivio host FFmpeg non corrispondente")
    for folder,file in ((artifact,"linked-symbols.txt"),(host,"metadata-host-symbols.txt")):
        text=(folder/file).read_text()
        if any(x in text for x in ("CreateUUID","CSettingsComponent","GetAdvancedSettings")) or any(x not in text for x in ("CDVDVideoCodecFFmpeg::UpdateName()","CDVDVideoCodecFFmpeg::GetHWAccel()","CProcessInfo::SetVideoDecoderName(","CDataCacheCore::SetVideoDecoderName(","CProcessInfo::SetVideoDimensions(","CDataCacheCore::SetVideoDimensions(","CProcessInfo::SetVideoPixelFormat(","CDataCacheCore::SetVideoPixelFormat(","avcodec_open2","avcodec_send_packet","avcodec_receive_frame","av_get_pix_fmt_name")):
            raise ValueError("Collegamento originale non corrispondente")
    if any(x not in (artifact/"linked-symbols.txt").read_text() for x in ("OSInitMutex","OSLockMutex","OSUnlockMutex","OSCreateThread","OSJoinThread")):raise ValueError("Native OSMutex/thread linkage mismatch")
    if "XbmcThreads::CRecursiveMutex::getRecursiveAttr()" not in (host/"metadata-host-symbols.txt").read_text():raise ValueError("Original host lock linkage mismatch")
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
    debug_expected="CDVDVideoCodecFFmpeg - Updated codec: ff-h264"
    debug_token="debug <general>: "
    combined=[]
    for x in raw:
        if x.startswith(oracle.PREFIX):combined.append(x)
        elif debug_token in x.lower() and "CDVDVideoCodecFFmpeg - Updated codec:" in x:combined.append(x[x.lower().index(debug_token)+len(debug_token):])
    expected=oracle.EXPECTED[:1]+[debug_expected]+oracle.EXPECTED[1:3]+[debug_expected]+oracle.EXPECTED[3:]
    ok=ok and not errors and combined==expected
    ok=ok and len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith("coreinit.exit(0)")
    return {"ok":ok,"markers":markers,"errors":errors,"ordered_debug_and_markers":combined,"guest_exit":[x[1] for x in exits]}

def self_test():
    assert oracle.classify("\n".join(oracle.EXPECTED))[0]
    debug="2027-01-01 00:00:00.001 T:12 debug <general>: CDVDVideoCodecFFmpeg - Updated codec: ff-h264"
    expected=oracle.EXPECTED[:1]+[debug]+oracle.EXPECTED[1:3]+[debug]+oracle.EXPECTED[3:]
    def log(lines):return "\n".join("[OSConsole] "+x for x in lines)+"\nThe title terminated the process by calling coreinit.exit(0)"
    assert classify_guest(log(expected))["ok"]
    assert classify_guest(log(expected).replace("debug <general>","DEBUG <general>"))["ok"]
    assert not classify_guest(log(expected).replace("exit(0)","exit(1)"))["ok"]
    assert not classify_guest(log(expected).split("The title terminated")[0])["ok"]
    for level in ("ERROR","error"):
        assert not classify_guest(log(expected[:2]+["2027-01-01 00:00:00.001 T:12 "+level+" <general>: unexpected"]+expected[2:]))["ok"]
    for i in range(len(expected)):
        assert not classify_guest(log(expected[:i]+expected[i+1:]))["ok"]
        assert not classify_guest(log(expected[:i]+[expected[i]]+expected[i:]))["ok"]
    assert not classify_guest(log(expected).replace("Updated codec: ff-h264","Updated codec: incorrect"))["ok"]
    print("KODI_WIIU_METADATA_PATCHED_CLASSIFIER_SELF_TEST_PASS")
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
    result["status"]="GUEST_METADATA_PASS" if result["ok"] else "GUEST_METADATA_FAIL"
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
