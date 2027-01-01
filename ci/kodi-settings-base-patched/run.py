#!/usr/bin/env python3
"""Gate reale settings/lib PPC, oracolo host/guest originale e provider Cemu sperimentale verificato."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-settings-base-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="0fc29aaa892fc571d7c4da23081c0315563ace88c24b4315321080698d4d7e2f":
    raise ValueError("Oracolo settings originale non corrispondente")
spec=importlib.util.spec_from_file_location("settings_original_oracle",ORACLE)
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
SOURCE="29a00d5e7572cabfe968c5b1fb7efe7f5acd98ee"
RPX_SHA="cfd77da1780f018ee173c3491f2ab18d138945114ee3e66352db524b29f1e8fe"
RPX_BYTES=874249
HOST_LOG_SHA="8cab2ab052ac58724c0ea815105648cbade0fb8845949d01d7bef9ce0f1476bc"
HOST_SOURCE_PROOF_SHA="42e9050340c5922e8aaac792bed4da5e179503fd92a6fcd3ad843f08e8acb6eb"
NATIVE_SOURCE_PROOF_SHA="e3361c7135d96070c592340def31ca88bc64386999a977cae19062bfa08ca960"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_artifact(artifact,host):
    p=artifact/"kodi-wiiu-settings-base-gate.rpx"
    data=p.read_bytes()
    if len(data)!=RPX_BYTES or data[:6]!=b"\x7fELF\x01\x02" or data[16:20]!=b"\xfe\x01\x00\x14":
        raise ValueError("RPX non corrispondente a formato/dimensione fissati")
    if hashlib.sha256(data).hexdigest()!=RPX_SHA:
        raise ValueError("RPX SHA256 diverso dal pin esterno")
    if (artifact/"source-commit.txt").read_text().splitlines()!=[SOURCE]:
        raise ValueError("Commit sorgente diverso dal pin esterno")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(RPX_SHA+"  "+p.name)!=1:
        raise ValueError("Manifest RPX incoerente")
    if sha(artifact/"settings-source-proof.txt")!=NATIVE_SOURCE_PROOF_SHA or sha(host/"settings-source-proof.txt")!=HOST_SOURCE_PROOF_SHA:
        raise ValueError("Prova sorgenti nativa/host non corrispondente")
    if sha(host/"host.log")!=HOST_LOG_SHA or not oracle.classify((host/"host.log").read_text())[0]:
        raise ValueError("Prova host reale non corrispondente")
    for directory in (artifact,host):
        if sha(directory/"controls-source-proof.txt")!="15ba6af3125fecc8e838d6321b7dd3fd7c0d88e991c69a7a6eb28e9e18ecd134":
            raise ValueError("Prova sorgenti controlli non corrispondente")
        if sha(directory/"settings-base-source-proof.txt")!="632446bfe625f84bf9c62682b5bb948501b69a4a78be580a71b8a0ff3ab9dbf2":
            raise ValueError("Prova sorgenti CSettingsBase non corrispondente")
    for directory,symbolfile,mapfile in ((artifact,"linked-symbols.txt","kodi-settings-base-gate.map"),(host,"settings-base-host-symbols.txt","settings-base-host.map")):
        symbols=(directory/symbolfile).read_text()
        if "CreateUUID" in symbols or "CXBMCTinyXML::Parse" in symbols:
            raise ValueError("UUID non supportato e' collegato")
        rows=(directory/mapfile).read_text().splitlines()
        for method in (".text._ZN8CSetting13MakeReference",".text._ZNK13CSettingsBase15SaveValuesToXml"):
            if not any(method in line and "0x00000000" in rows[i+1] for i,line in enumerate(rows[:-1])):
                raise ValueError("Percorso non supportato non scartato dal link GC")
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
    oracle.self_test()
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
    print("KODI_WIIU_SETTINGS_BASE_PATCHED_CLASSIFIER_SELF_TEST_PASS")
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
    result["status"]="GUEST_SETTINGS_BASE_PASS" if result["ok"] else "GUEST_SETTINGS_BASE_FAIL"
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
