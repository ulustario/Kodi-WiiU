#!/usr/bin/env python3
"""Gate reale iconv/lib PPC, oracolo host/guest originale e provider Cemu sperimentale verificato."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-iconv-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="14ebb0dcfcc52306c440332ef6c004748ef1039c59574c74bf0a9ea92e244ebf":
    raise ValueError("Oracolo iconv originale non corrispondente")
spec=importlib.util.spec_from_file_location("iconv_original_oracle",ORACLE)
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
SOURCE="6e25fee0e3bbd21390bc56fa5dc5edb4ad95aed2"
RPX_SHA="8bc35003a1262bafa444917ba2b7f61d7c736bed2489f369f2d0bc17fb2e5a18"
RPX_BYTES=872867
HOST_LOG_SHA="e13a1761be195bf51cff3f06a23b3b63e631a36a0387fde4bd91579bef45588b"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_artifact(artifact,host):
    p=artifact/"kodi-wiiu-iconv-gate.rpx"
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
    for path in (artifact/"iconv/libiconv-Kodi-Makefile",host/"libiconv-Kodi-Makefile"):
        b=path.read_bytes()
        if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()!="b63d6978fb04c01f2476c167ae4d99344e5b5096":
            raise ValueError("Origine Kodi libiconv non corrispondente")
    if sha(artifact/"iconv/identity.txt")!="1986ed51fe5b49b34473021c6b3000b4c3abef05ecfa932cbf048bb9d2cb94d5":
        raise ValueError("Identita prefisso target diversa")
    manifest=(artifact/"iconv/installed.sha256").read_text().splitlines()
    for entry in ("ec0fee4cf66a865d30f78933c529e9f88c4bae1b389099a10fcc8fa3d7e1ffe7  lib/libiconv.a","e91292216b94f7c6f249414260e827f11c051ed148a57ee3d6dac77bc5116c18  include/iconv.h"):
        if entry not in manifest:raise ValueError("Prefisso target diverso")
    headers=(artifact/"iconv/iconv-target-archive-headers.txt").read_text().splitlines()
    if len(headers)!=4 or headers[-1]!="members 3" or any("ELF32 BE PPC ET_REL" not in x for x in headers[:-1]):
        raise ValueError("Membri ICONV target non corrispondenti")
    host_manifest=(host/"installed-sha256.txt").read_text()
    for digest in ("2a41746f232f3d3651af9906f059fb51928ffd489ee7f719b9787ff28f1c5ab1","e91292216b94f7c6f249414260e827f11c051ed148a57ee3d6dac77bc5116c18"):
        if digest not in host_manifest:raise ValueError("Archivio/intestazione host non corrispondente")
    for name,digest in (("COPYING","8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903"),("COPYING.LIB","dc626520dcd53a22f727af3ee42c770e56c97a64fe3adb063799d8ab032fe551")):
        if sha(artifact/("iconv/"+name))!=digest or sha(host/name)!=digest:raise ValueError("Licenza originale non corrispondente")
    for folder in (artifact,host):
        names={x.split()[-1] for x in (folder/"linked-symbols.txt").read_text().splitlines() if x.split()}
        if not {"libiconv_open","libiconv_close","libiconv","_libiconv_version"}<=names:
            raise ValueError("Simboli iconv originali non collegati")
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
    print("KODI_WIIU_ICONV_PATCHED_CLASSIFIER_SELF_TEST_PASS")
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
    result["status"]="GUEST_ICONV_PASS" if result["ok"] else "GUEST_ICONV_FAIL"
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
