#!/usr/bin/env python3
"""RPX standalone immutabile, provider trap storico e oracolo PPC stretto."""
import argparse,hashlib,json,sys
from pathlib import Path
from oracle import classify,self_test
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
SOURCE="5d8e2d6d4a31cb8b310cf9ece33e92637bad9edd"
RPX_SHA="b06301b3a40353a0eec518ae53ee32de5f194eae5c770949251a11949d3bb0d5"
RPX_BYTES=54364
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify_artifact(artifact):
    rpx=artifact/"cemu-packet-predicate-gate.rpx";raw=rpx.read_bytes()
    if len(raw)!=RPX_BYTES or raw[:6]!=b"\x7fELF\x01\x02" or raw[16:20]!=b"\xfe\x01\x00\x14" or sha(rpx)!=RPX_SHA:
        raise ValueError("RPX non corrispondente")
    if (artifact/"source-commit.txt").read_text().splitlines()!=[SOURCE]:
        raise ValueError("Sorgente non corrispondente")
    for n,h in {"SHA256SUMS":"c8cf9c3d7a6dc45756068efe7268cf77eccfa0d08e78e920f8d4c411f078a659",
        "target-elf.txt":"d52a6686518810d4c850790d82e2844804179a050993c5846788785a6a9922a3",
        "wut-version.txt":"1be43ff780ab37ca9a08484b6cdf32b6e64b1a005b466cd95282d48a018746f8",
        "linked-symbols.txt":"ac8560cdc073e6956d77baf4c1abe976bb56cd42c8492712491254fc41e98c05",
        "packet-predicate-disassembly.txt":"eb7ff8481c6f9823115ab3c4f26b90c60c73e9dee06293296eec98c672f00b35",
        "duration-predicate-disassembly.txt":"44249c6e0f45d90752916ea0706ce11c79f8da72755971ce9502a0195fe0296d",
        "duration-trace-disassembly.txt":"b2b05ee819eca4e29b4cae153074e6dc5c55f7d060dc11be906a174ee07795ea",
        "duration-uncertain-disassembly.txt":"195ebf90b6d09f6fcabdd939ef39a316f2e1d806f1258ed202dd2db8651056dc",
        "duration-uncertain-trace-disassembly.txt":"96e96330c154d0aa6b63a7c29881ca981aaa269197a3d16890cef07a8e78d2c1"}.items():
        if sha(artifact/n)!=h:raise ValueError("Prova nativa non corrispondente: "+n)
    return rpx
def run(a):
    if a.cemu_sha!=launcher.CEMU_SHA or a.manifest_sha!=launcher.MANIFEST_SHA:
        raise ValueError("Pin provider storico non corrispondente")
    rpx=verify_artifact(a.artifact)
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/"input-proof.json").write_text(json.dumps(dict(source=SOURCE,rpx_sha256=RPX_SHA,
        cemu_sha256=a.cemu_sha,manifest_sha256=a.manifest_sha,mode=a.mode,
        original_sd_rpx="1fca6a8681447785f49782a67031ffdb611ec95ddba4c28bb0e48bf879c1f4b9",
        original_instruction_addresses="0200a820-0200a884,0200aa94-0200aab4"),indent=2))
    outcome=launcher.run_guest(a.package,rpx,a.output,a.mode,120,lambda log:classify(log)["guest_terminal"])
    log=outcome["log"];result=classify(log)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:"[OSConsole] CEMU_PACKET_PREDICATE_" in line)
    stopped=outcome["host_stopped_by_harness"];reason=outcome["harness_reason"];rc=outcome["host_process_rc"]
    guest_ok=result["ok"]
    natural=reason=="EMULATOR_EXITED" and not stopped
    cleanup=reason=="GUEST_TERMINAL" and stopped and guest_ok
    result.update(mode=a.mode,mode_verified=mode_ok,harness_reason=reason,
        host_stopped_by_harness=stopped,host_process_rc=rc,guest_exit_verified=guest_ok,
        host_natural_exit=natural,host_cleanup_after_guest_exit=cleanup,
        rpx_sha256=RPX_SHA,source=SOURCE,cemu_sha256=outcome["cemu_sha256"],
        manifest_sha256=outcome["manifest_sha256"],ok=guest_ok and mode_ok and rc==0 and (natural or cleanup))
    result["status"]="GUEST_PACKET_PREDICATE_PASS" if result["ok"] else "GUEST_PACKET_PREDICATE_FAIL"
    (a.output/"summary.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    return result["ok"]
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true");p.add_argument("--package",type=Path);p.add_argument("--artifact",type=Path)
    p.add_argument("--output",type=Path);p.add_argument("--mode",choices=["jit","interp"]);p.add_argument("--cemu-sha");p.add_argument("--manifest-sha")
    a=p.parse_args()
    if a.self_test:self_test();return
    if not all((a.package,a.artifact,a.output,a.mode,a.cemu_sha,a.manifest_sha)):p.error("specificare tutti pin e directory")
    raise SystemExit(0 if run(a) else 1)
if __name__=="__main__":main()
