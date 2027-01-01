#!/usr/bin/env python3
"""Gate reale CXBMCTinyXML explicit Parse PPC, oracolo host/guest originale e provider Cemu sperimentale verificato."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-xml-explicit-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="9007ace768eb6c04e619597e3110e540529b0f13a718a497d6b7692c3d469471":
    raise ValueError("Oracolo iconv originale non corrispondente")
spec=importlib.util.spec_from_file_location("xml_explicit_original_oracle",ORACLE)
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
SOURCE="a593581e48eb2d0461bafb6e8225ebc1ba84df65"
RPX_SHA="fdbd4a7fb2f53e3450974a1ac3eb726e59232600ba7fb1fb55d857a7517860de"
RPX_BYTES=750576
HOST_LOG_SHA="6e9be43edf7d9749823206d037b55df03c7d5f50f391db10fa83a7935caed75c"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_artifact(artifact,host):
    p=artifact/"kodi-wiiu-xml-explicit-gate.rpx"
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
        if sha(folder/"xml-explicit-source-proof.txt")!="e918515b7afafb6590f4903234ca5f51058a140e6604bac665ee5b154dca19a6" or sha(folder/"regex-source-proof.txt")!="2f0c10728e254d936cf8fa067134765378941758963dbf83c772167fbe313bd3" or sha(folder/"clog-source-proof.txt")!="5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a":
            raise ValueError("Sorgenti originali non corrispondenti")
    if sha(artifact/"log/log-deps-identity.txt")!="7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7" or sha(artifact/"log/installed.sha256")!="f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48":
        raise ValueError("Dipendenze originali logging non corrispondenti")
    if sha(artifact/"xml/installed.sha256")!="5d57c3428a149de2d43cac71a6264e01a46ac3f337d60ff3200ed27b37a769a1" or sha(artifact/"pcre/installed.sha256")!="655aaa03363354544cec35531a65ae8816a31b5b7bc8a9f8102f1ac781f75f56":
        raise ValueError("Dipendenze originali XML/PCRE non corrispondenti")
    for folder,file in ((artifact,"linked-symbols.txt"),(host,"xml-explicit-host-symbols.txt")):
        text=(folder/file).read_text()
        if any(x in text for x in ("CreateUUID","g_charsetConverter","g_langInfo","CCharsetConverter::CCharsetConverter(")) or any(x not in text for x in ("CXBMCTinyXML::Parse(","CXBMCTinyXML::InternalParse(","CRegExp::RegComp(","CRegExp::PrivateRegFind(","pcre_compile","pcre_exec")):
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
    print("KODI_WIIU_XML_EXPLICIT_PATCHED_CLASSIFIER_SELF_TEST_PASS")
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
    result["status"]="GUEST_XML_EXPLICIT_PASS" if result["ok"] else "GUEST_XML_EXPLICIT_FAIL"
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
