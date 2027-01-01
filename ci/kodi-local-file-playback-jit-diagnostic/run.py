#!/usr/bin/env python3
"""Gate reale Local SD File Playback PPC, oracolo host/guest originale e provider Cemu sperimentale verificato."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-local-file-playback-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="4e74904c888b001302ddd803fbfefa1f7a257e87144f7386c578c65d8c189bfe":
    raise ValueError("Oracolo playback originale non corrispondente")
spec=importlib.util.spec_from_file_location("local_file_playback_original_oracle",ORACLE)
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
SOURCE="431a0c15fa38e20c901af9652c1ec77279d80d50"
RPX_SHA="06ac15143a01eec0ece74d6c5913b9173b465af54e4a47486c8d33aa27ae78c1"
RPX_BYTES=1371665
HOST_LOG_SHA='823a3dd9e581c5d753b87eed3a27fb466ed76b682d14167a2152c1cd1390b70c'
FIXTURES={"sample.mp4":(10061,"6c0b60742cb199f82d435c61f5524b6c3e76b6d4e0d082ddb687ddcd4cd2dbbb"),"tiny.mp4":(4,"8950abfda7b727630760dd35bcf5c3daa7631aff223a90f7728c0d2521dde10c"),"malformed.mp4":(64,"be4d3ed1fc5f5cfa00735b28605a975f3293fa235d23abb1d9dea380fba0fb87"),"oversize.mp4":(16777217,"1003b1b5dc078189799a1216ce0f9fbcebb94e8b6b83c58c4b03345f07f94ced")}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_artifact(artifact,host):
    p=artifact/"kodi-wiiu-local-file-playback-gate.rpx"
    data=p.read_bytes()
    if len(data)!=RPX_BYTES or data[:6]!=b"\x7fELF\x01\x02" or data[16:20]!=b"\xfe\x01\x00\x14" or sha(p)!=RPX_SHA:raise ValueError("RPX pin mismatch")
    if (artifact/"source-commit.txt").read_text().splitlines()!=[SOURCE]:raise ValueError("Source commit mismatch")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:raise ValueError("RPX manifest mismatch")
    for n,h in {"critical-source-proof.txt":"b4c1e55354f74cee9a4e564b9afbaecaa2ffb36cb898f1915eddf64005c5fb2a","picture-source-proof.txt":"7bf3c8e778ca6ba899a88d20f0eb0bab06e5166e31cf72bdc249619867fc7374","source-proof.txt":"ba485f1d87cc31f7c1c34b9596a56ced015d5a73072169fde7a190d0498f85ba","local-file-source-proof.txt":"8d56ed51f814fc4bd115b8ecac179c626f2428cb4c4c97f5139d681d21c16504","ffmpeg-identity.txt":"dda50b288929536f3969fd1b238b5148894d44fd9545794b24b43b86b2eb0dd5","installed.sha256":"3a4895481e349b6809b213e314f01b5761884f8bf93485af83b90995f0773fff","target-preprocessor.txt":"f5e86f5f72a4fb237f7b31159bd6adfa4f882fe36f4f5dee881ab314604128e3"}.items():
        if sha(artifact/n)!=h:raise ValueError("Exact source/provider proof mismatch "+n)
    for n,h in {"wut-sd-source-proof.txt":"116b3102d215d845205a765eecbfeb46fbcaf7402e9d6c145ca011a5695dd425","wut-sd-header-proof.txt":"d5c5db0c19b3822358ef7769702463771d2ea9a8feb5e35c9a030f4fb9f2caaa","wut-version.txt":"1be43ff780ab37ca9a08484b6cdf32b6e64b1a005b466cd95282d48a018746f8","sd-fixtures.sha256":"5bd6d455d8ac8819b0fd24eb39c79a7f1623833596d4aaa494bf7b1b0dc4c822"}.items():
        if sha(artifact/n)!=h:raise ValueError("SD source/fixture manifest mismatch "+n)
    for n,(size,digest) in FIXTURES.items():
        f=artifact/"sd-fixtures"/n
        if len(f.read_bytes())!=size or sha(f)!=digest:raise ValueError("Controlled SD fixture mismatch "+n)
    if sha(host/"host.log")!=HOST_LOG_SHA or not oracle.classify((host/"host.log").read_text())[0]:raise ValueError("Exact real host oracle mismatch")
    for n,h in {"local-file-source-proof.txt":"8d56ed51f814fc4bd115b8ecac179c626f2428cb4c4c97f5139d681d21c16504","critical-source-proof.txt":"b4c1e55354f74cee9a4e564b9afbaecaa2ffb36cb898f1915eddf64005c5fb2a","picture-source-proof.txt":"7bf3c8e778ca6ba899a88d20f0eb0bab06e5166e31cf72bdc249619867fc7374","source-proof.txt":"ba485f1d87cc31f7c1c34b9596a56ced015d5a73072169fde7a190d0498f85ba","ffmpeg-host-sha256.txt":"69013266e6b7dd71300a8c8cb072c592f3417524b00d8fde6a6c0cefa9543a96"}.items():
        if sha(host/n)!=h:raise ValueError("Exact host source proof mismatch "+n)
    linked=(artifact/"linked-symbols.txt").read_text()
    if any(x not in linked for x in ("VideoPicture::CopyRef(","VideoPicture::Reset()","CDVDVideoCodecFFmpeg::GetPictureCommon(","av_frame_move_ref","CVideoBufferPoolFFmpeg::Get()","CConvertMatrix::GetYuvMat()","kodi_local_file_playback::PlayMountedSdFile(","avformat_open_input","avio_alloc_context","WHBMountSdCard","WHBGetSdCardMountPath","WHBUnmountSdCard","FSGetMountSource","FSMount","FSUnmount","fopen","fread","fseek","fstat","fclose","avcodec_send_packet","avcodec_receive_frame","OSInitMutex","OSLockMutex","OSUnlockMutex")):raise ValueError("Exact original linked symbols mismatch")
    return p

def classify_guest(log):
    raw=[];exits=[];terminal=[]
    for i,line in enumerate(log.splitlines()):
        if "The title terminated the process by calling coreinit.exit(" in line: exits.append((i,line))
        if "[OSConsole] " not in line:continue
        value=line.split("[OSConsole] ",1)[1].strip()
        raw.append(value)
        if value in (oracle.expected(True)[-1],oracle.expected(True)[-1].replace("PASS rc=0","FAIL rc=1")):terminal.append((i,value))
    ok,markers=oracle.classify("\n".join(raw),True)
    sd_unsupported=[x for x in log.splitlines() if ("fsunmount" in x.lower() or "fsaunmount" in x.lower()) and any(y in x.lower() for y in ("unsupported","unimplemented","unknown","missing"))]
    guest_terminal=bool(len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0][0] and ((terminal[0][1]==oracle.expected(True)[-1] and exits[0][1].endswith("coreinit.exit(0)")) or ("FAIL rc=1" in terminal[0][1] and exits[0][1].endswith("coreinit.exit(1)"))))
    ok=ok and guest_terminal and not sd_unsupported and terminal[0][1]==oracle.expected(True)[-1]
    return {"ok":ok,"markers":markers,"sd_unmount_unsupported":sd_unsupported,"guest_terminal":guest_terminal,"guest_exit":[x[1] for x in exits]}
def self_test():
    expected=oracle.expected(True)
    def log(lines):return "\n".join("[OSConsole] "+x for x in lines)+"\nThe title terminated the process by calling coreinit.exit(0)"
    assert classify_guest(log(expected))["ok"]
    assert not classify_guest(log(expected)+"\nUnsupported lib call: coreinit.FSUnmount")["ok"]
    assert not classify_guest(log(expected).replace("exit(0)","exit(1)"))["ok"]
    assert not classify_guest(log(expected).split("The title terminated")[0])["ok"]
    for i in range(len(expected)):
        assert not classify_guest(log(expected[:i]+expected[i+1:]))["ok"]
        assert not classify_guest(log(expected[:i]+[expected[i]]+expected[i:]))["ok"]
    failure=log(expected[:-1]+[expected[-1].replace("PASS rc=0","FAIL rc=1")]).replace("exit(0)","exit(1)")
    assert classify_guest(failure)["guest_terminal"] and not classify_guest(failure)["ok"]
    print("KODI_WIIU_LOCAL_FILE_SD_CLASSIFIER_SELF_TEST_PASS")
def run(a):
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError("Pin esterno provider non corrispondente")
    rpx=verify_artifact(a.artifact.resolve(),a.host.resolve())
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps(dict(cemu_sha256=a.cemu_sha,
        manifest_sha256=a.manifest_sha,rpx_sha256=RPX_SHA,source=SOURCE,mode=a.mode,
        oracle_sha256=sha(ORACLE),sd_manifest_sha256=sha(a.artifact/'sd-fixtures.sha256'),actual_host_log_sha256=HOST_LOG_SHA,sd_mount_source='Cemu a6fb0a48 coreinit_FS.cpp blob0fc8912f290518c83a9514b4748a73071d36c40c, CemuApp.cpp blobc3606292ecc3db702e1475a1c2cf544abb5d4ba0'),indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,lambda log: classify_guest(log)["guest_terminal"],sd_content=a.artifact/"sd-fixtures")
    log=outcome["log"]
    result=classify_guest(log)
    result["failure_diagnostics"]=[x for x in log.splitlines() if "[OSConsole] KODI_WIIU_LOCAL_FILE_DIAG " in x]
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
    result["status"]="GUEST_LOCAL_FILE_PLAYBACK_PASS" if result["ok"] else "GUEST_LOCAL_FILE_PLAYBACK_FAIL"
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
