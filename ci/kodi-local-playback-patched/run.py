#!/usr/bin/env python3
"""Gate reale Local Playback PPC, oracolo host/guest originale e provider Cemu sperimentale verificato."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-local-playback-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="6bf5aa74dc2ba9bda0064d36401250bb93c6c6668d7196edf20e9f5607dc5707":
    raise ValueError("Oracolo playback originale non corrispondente")
spec=importlib.util.spec_from_file_location("local_playback_original_oracle",ORACLE)
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
SOURCE="4f1db91aa74f70aa146f3b94fefd9a53aedb81b2"
RPX_SHA="d1ee68254ca56570f4dc612a13660b83423d19f726cb39970cb52f287eed8791"
RPX_BYTES=1373534

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_artifact(artifact):
    p=artifact/"kodi-wiiu-local-playback-gate.rpx"
    data=p.read_bytes()
    if len(data)!=RPX_BYTES or data[:6]!=b"\x7fELF\x01\x02" or data[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX pin mismatch")
    if (artifact/"source-commit.txt").read_text().splitlines()!=[SOURCE]:raise ValueError("Source commit mismatch")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:raise ValueError("RPX manifest mismatch")
    for n,h in {"critical-source-proof.txt":"b4c1e55354f74cee9a4e564b9afbaecaa2ffb36cb898f1915eddf64005c5fb2a","picture-source-proof.txt":"7bf3c8e778ca6ba899a88d20f0eb0bab06e5166e31cf72bdc249619867fc7374","source-proof.txt":"ba485f1d87cc31f7c1c34b9596a56ced015d5a73072169fde7a190d0498f85ba","local-playback-source-proof.txt":"8d56ed51f814fc4bd115b8ecac179c626f2428cb4c4c97f5139d681d21c16504","ffmpeg-identity.txt":"dda50b288929536f3969fd1b238b5148894d44fd9545794b24b43b86b2eb0dd5","installed.sha256":"3a4895481e349b6809b213e314f01b5761884f8bf93485af83b90995f0773fff","target-preprocessor.txt":"f5e86f5f72a4fb237f7b31159bd6adfa4f882fe36f4f5dee881ab314604128e3"}.items():
        if sha(artifact/n)!=h:raise ValueError("Exact source/provider proof mismatch "+n)
    linked=(artifact/"linked-symbols.txt").read_text()
    if any(x not in linked for x in ("VideoPicture::CopyRef(","VideoPicture::Reset()","CDVDVideoCodecFFmpeg::GetPictureCommon(","av_frame_move_ref","CVideoBufferPoolFFmpeg::Get()","CConvertMatrix::GetYuvMat()","kodi_local_playback::PlayFixture(","KodiDecodeToPicture","avcodec_send_packet","avcodec_receive_frame","OSInitMutex","OSLockMutex","OSUnlockMutex")):raise ValueError("Exact original linked symbols mismatch")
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
    bridge=["KODI_WIIU_PICTURE_DECODE hw=0 sent=8 before=8 after=8 timebase=1000000","KODI_PICTURE_TRACE cleanup_done hw=0 rc=0"]
    combined=[x for x in raw if x.startswith(oracle.PREFIX) or x.startswith("KODI_WIIU_PICTURE_DECODE") or x.startswith("KODI_PICTURE_TRACE cleanup_done")]
    expected=oracle.EXPECTED[:8]+bridge+oracle.EXPECTED[8:9]+bridge+oracle.EXPECTED[9:]
    ok=ok and combined==expected
    ok=ok and len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith("coreinit.exit(0)")
    return {"ok":ok,"markers":markers,"ordered_bridge_and_markers":combined,"guest_exit":[x[1] for x in exits]}

def self_test():
    assert oracle.classify("\n".join(oracle.EXPECTED))[0]
    bridge=["KODI_WIIU_PICTURE_DECODE hw=0 sent=8 before=8 after=8 timebase=1000000","KODI_PICTURE_TRACE cleanup_done hw=0 rc=0"]
    expected=oracle.EXPECTED[:8]+bridge+oracle.EXPECTED[8:9]+bridge+oracle.EXPECTED[9:]
    def log(lines):return "\n".join("[OSConsole] "+x for x in lines)+"\nThe title terminated the process by calling coreinit.exit(0)"
    assert classify_guest(log(expected))["ok"]
    assert not classify_guest(log(expected).replace("exit(0)","exit(1)"))["ok"]
    assert not classify_guest(log(expected).split("The title terminated")[0])["ok"]
    for i in range(len(expected)):
        assert not classify_guest(log(expected[:i]+expected[i+1:]))["ok"]
        assert not classify_guest(log(expected[:i]+[expected[i]]+expected[i:]))["ok"]
    print("KODI_WIIU_LOCAL_PLAYBACK_CLASSIFIER_SELF_TEST_PASS")
def run(a):
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError("Pin esterno provider non corrispondente")
    rpx=verify_artifact(a.artifact.resolve())
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps(dict(cemu_sha256=a.cemu_sha,
        manifest_sha256=a.manifest_sha,rpx_sha256=RPX_SHA,source=SOURCE,mode=a.mode,
        oracle_sha256=sha(ORACLE)),indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,lambda log: classify_guest(log)["ok"])
    log=outcome["log"]
    result=classify_guest(log)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:"[OSConsole] KODI_" in line)
    trap=[l for l in log.splitlines() if "CEMU_PPC_TRAP_TAKEN HLE" in l]
    reason=outcome["harness_reason"];stopped=outcome["host_stopped_by_harness"];rc=outcome["host_process_rc"]
    result.update(mode=a.mode,mode_verified=mode_ok,trap_diagnostics=trap,
        harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,
        rpx_sha256=RPX_SHA,cemu_sha256=outcome["cemu_sha256"],
        manifest_sha256=outcome["manifest_sha256"],source=SOURCE)
    # coreinit.exit(0) termina il guest, non necessariamente la GUI Cemu.
    # Il launcher puo chiudere il provider soltanto dopo l\x27oracolo guest completo.
    result["guest_exit_verified"]=result["ok"]
    result["host_natural_exit"]=reason=="EMULATOR_EXITED" and not stopped
    result["host_cleanup_after_guest_exit"]=reason=="GUEST_TERMINAL" and result["guest_exit_verified"] and stopped
    lifecycle_ok=(reason=="GUEST_TERMINAL" or result["host_natural_exit"]) and rc==0
    result["ok"]=result["guest_exit_verified"] and mode_ok and not trap and lifecycle_ok
    result["status"]="GUEST_LOCAL_PLAYBACK_PASS" if result["ok"] else "GUEST_LOCAL_PLAYBACK_FAIL"
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["ok"]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--package",type=Path);p.add_argument("--artifact",type=Path)
    p.add_argument("--cemu-sha");p.add_argument("--manifest-sha")
    p.add_argument("--mode",choices=["jit","interp"]);p.add_argument("--output",type=Path)
    p.add_argument("--seconds",type=int,choices=range(30,601))
    a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.cemu_sha,a.manifest_sha,a.mode,a.output,a.seconds)):
        p.error("specificare tutti i pin e directory")
    raise SystemExit(0 if run(a) else 1)
if __name__=="__main__":
    main()
