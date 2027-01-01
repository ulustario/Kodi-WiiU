#!/usr/bin/env python3
"""Strict offline metadata selftest guest; no SMB client/process."""
import argparse,hashlib,json,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
PIN=Path(__file__).with_name("pin.json")
EXPECTED=[
    "KODI_SMB_VFS_SELFTEST_SEEK vectors=6912 valid=1057 rejected=5855",
    "KODI_SMB_VFS_SELFTEST_PASS checks=13875 network=0 rc=0",
]
EXIT="The title terminated the process by calling coreinit.exit(0)"
def classify(log):
    markers=[]; exits=[]
    for i,line in enumerate(log.splitlines()):
        if "[OSConsole] " in line:
            value=line.split("[OSConsole] ",1)[1].strip()
            if value.startswith("KODI_SMB_VFS_SELFTEST_"):
                markers.append((i,value))
        elif "The title terminated the process by calling coreinit.exit(" in line:
            exits.append((i,line.strip()))
    values=[v for _,v in markers]
    done=bool(exits) or any("SELFTEST_FAIL" in v or "SELFTEST_BAD" in v for v in values)
    ok=values==EXPECTED and len(exits)==1 and exits[0][0]>markers[-1][0] and exits[0][1].endswith(EXIT)
    return dict(ok=ok,done=done,markers=values,guest_exit=[v for _,v in exits])
def selftest():
    def raw(values,exit_line=EXIT):
        return "\n".join("[OSConsole] "+x for x in values)+"\n"+exit_line
    assert classify(raw(EXPECTED))["ok"]
    assert not classify(raw(EXPECTED,""))["done"]
    for i in range(len(EXPECTED)):
        assert not classify(raw(EXPECTED[:i]+EXPECTED[i+1:]))["ok"]
        assert not classify(raw(EXPECTED[:i]+[EXPECTED[i]]+EXPECTED[i:]))["ok"]
    for before,after in [("6912","6911"),("1057","1056"),("5855","5856"),("13875","13874"),("network=0","network=1"),("rc=0","rc=1"),("exit(0)","exit(1)")]:
        assert not classify(raw(EXPECTED).replace(before,after))["ok"]
    assert not classify(raw(EXPECTED,EXIT+"\n"+EXIT))["ok"]
    assert not classify("\n".join(EXPECTED)+"\n"+EXIT)["ok"]
    print("KODI_SMB_VFS_SELFTEST_CLASSIFIER_PASS")
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def run(a):
    pin=json.loads(PIN.read_text())
    artifact=a.artifact.resolve()
    rpx=artifact/"kodi-wiiu-vfs-selftest.rpx"
    data=rpx.read_bytes()
    if len(data)!=pin["rpx_bytes"] or data[:6]!=b"\x7fELF\x01\x02" or data[16:20]!=b"\xfe\x01\x00\x14" or sha(rpx)!=pin["rpx_sha"]:
        raise ValueError("RPX pin mismatch")
    if (artifact/"SHA256SUMS").read_text().splitlines()!=[pin["rpx_sha"]+"  "+rpx.name]:
        raise ValueError("RPX manifest mismatch")
    if sha(artifact/"contract/contract.o")!=pin["contract_sha"] or (artifact/"oracle.sha256").read_text().split()[0]!=pin["oracle_sha"]:
        raise ValueError("contract or oracle pin mismatch")
    output=a.output.resolve(); output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps({**pin,"mode":a.mode,"cemu":launcher.CEMU_SHA,"manifest":launcher.MANIFEST_SHA},indent=2))
    outcome=launcher.run_guest(a.package,rpx,output,a.mode,a.seconds,lambda log:classify(log)["done"])
    log=outcome["log"]; result=classify(log)
    mode_ok=launcher.mode_verified(log,a.mode,lambda line:"KODI_SMB_VFS_SELFTEST_" in line)
    trap=[l for l in log.splitlines() if "CEMU_PPC_TRAP_TAKEN HLE" in l]
    reason=outcome["harness_reason"]; stopped=outcome["host_stopped_by_harness"]; rc=outcome["host_process_rc"]
    result.update(mode=a.mode,mode_verified=mode_ok,trap_diagnostics=trap,
                  harness_reason=reason,host_stopped_by_harness=stopped,host_process_rc=rc,
                  rpx_sha256=pin["rpx_sha"],cemu_sha256=outcome["cemu_sha256"],manifest_sha256=outcome["manifest_sha256"])
    result["ok"]=result["ok"] and mode_ok and not trap and reason!="LOG_LIMIT" and (stopped or rc==0)
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return result["ok"]
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--package",type=Path);p.add_argument("--artifact",type=Path)
    p.add_argument("--mode",choices=["jit","interp"]);p.add_argument("--output",type=Path)
    p.add_argument("--seconds",type=int)
    a=p.parse_args()
    if a.self_test:selftest();return
    if not all((a.package,a.artifact,a.mode,a.output,a.seconds)):p.error("missing arguments")
    raise SystemExit(0 if run(a) else 1)
if __name__=="__main__":main()
