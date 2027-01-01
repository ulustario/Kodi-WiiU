#!/usr/bin/env python3
"""Gate reale CCharsetConverter statico PPC, oracolo host/guest originale e provider Cemu sperimentale verificato."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
ORACLE=CI.parent/"kodi-charset-static-gate/tests/oracle.py"
if hashlib.sha256(ORACLE.read_bytes()).hexdigest()!="fb2084410342583000f665be2e90c0c5319ede435e9c3caaa0d34abd8af462bf":
    raise ValueError("Oracolo iconv originale non corrispondente")
spec=importlib.util.spec_from_file_location("charset_static_original_oracle",ORACLE)
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
SOURCE="df1ee27e4dd01541bb0f8ac0aaeb953194e27d46"
RPX_SHA="a7a323e37cbc648e874699e561d1dd70d3160d1845af2febceb488342411d23a"
RPX_BYTES=1380998
HOST_LOG_SHA="6c120e43466f6fa5ce5d3e0a75b0b68d1a7ccf2e566244b97c18ee9a0b403556"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_artifact(artifact,host):
    p=artifact/"kodi-wiiu-charset-static-gate.rpx"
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
    for path in (artifact/"iconv/libiconv-Kodi-Makefile",host/"iconv/libiconv-Kodi-Makefile"):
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
    host_manifest=(host/"iconv/installed-sha256.txt").read_text()
    for digest in ("17a1a207465c40cbdb06d632870953579686d752030d0795e964ebdfac0f7180","e91292216b94f7c6f249414260e827f11c051ed148a57ee3d6dac77bc5116c18"):
        if digest not in host_manifest:raise ValueError("Archivio/intestazione host non corrispondente")
    for name,digest in (("COPYING","8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903"),("COPYING.LIB","dc626520dcd53a22f727af3ee42c770e56c97a64fe3adb063799d8ab032fe551")):
        if sha(artifact/("iconv/"+name))!=digest or sha(host/("iconv/"+name))!=digest:raise ValueError("Licenza originale non corrispondente")
    for folder,file in ((artifact,"linked-symbols.txt"),(host,"charset-static-host-symbols.txt")):
        names={x.split()[-1] for x in (folder/file).read_text().splitlines() if x.split()}
        if not {"libiconv_open","libiconv_close","libiconv","_libiconv_version"}<=names:
            raise ValueError("Simboli iconv originali non collegati")
    for folder in (artifact,host):
        if sha(folder/"charset-source-proof.txt")!="ffef8e3f4502d4386decaedee673b29c86036101642ad2481d20ef22654288e4" or sha(folder/"clog-source-proof.txt")!="5a6ce18e4105920e8755edc318aa650a305062fa1c05da2173c80981d92a893a":
            raise ValueError("Sorgenti originali non corrispondenti")
    if sha(artifact/"log-deps-identity.txt")!="7668fdeb2dfda65e9d949e314c9f233bf12fe38c3c9cf6dd92f9bf30314a00f7" or sha(artifact/"installed.sha256")!="f48dc2f146ee1e5ce8f7c101081be4a6a5a04b354a4c17dc9cb35088e2199b48":
        raise ValueError("Dipendenze originali logging non corrispondenti")
    for folder,file in ((artifact,"linked-symbols.txt"),(host,"charset-static-host-symbols.txt")):
        text=(folder/file).read_text()
        if any(x in text for x in ("CreateUUID","g_charsetConverter","CCharsetConverter::CCharsetConverter(")) or text.count(" T CCharsetConverter::utf8To(")!=3 or text.count(" T CCharsetConverter::ToUtf8(")!=1:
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
    payload='customConvert: iconv_open() for "UTF8" -> "UTF-8" failed, errno = 22 (Invalid argument)'
    ordered=[x for x in raw if x.startswith(oracle.PREFIX) or error_payload(x) is not None]
    expected=oracle.EXPECTED[:3]+[payload,payload]+oracle.EXPECTED[3:]
    ordered=[error_payload(x) if error_payload(x) is not None else x for x in ordered]
    ok=ok and errors==[payload,payload] and ordered==expected
    ok=ok and len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith("coreinit.exit(0)")
    return {"ok":ok,"markers":markers,"errors":errors,"guest_exit":[x[1] for x in exits]}

def self_test():
    assert oracle.classify("\n".join(oracle.EXPECTED))[0]
    error='2027-01-01 00:00:00.001 T:12 ERROR <general>: customConvert: iconv_open() for "UTF8" -> "UTF-8" failed, errno = 22 (Invalid argument)'
    expected=oracle.EXPECTED[:3]+[error,error]+oracle.EXPECTED[3:]
    def log(lines):return "\n".join("[OSConsole] "+x for x in lines)+"\nThe title terminated the process by calling coreinit.exit(0)"
    assert classify_guest(log(expected))["ok"]
    assert classify_guest(log(expected).replace("ERROR <general>: ","error <general>: "))["ok"]
    assert not classify_guest(log(expected).replace("errno = 22","errno = 23"))["ok"]
    assert not classify_guest(log(expected).replace("exit(0)","exit(1)"))["ok"]
    assert not classify_guest(log(expected).split("The title terminated")[0])["ok"]
    for i in range(len(expected)):
        assert not classify_guest(log(expected[:i]+expected[i+1:]))["ok"]
        assert not classify_guest(log(expected[:i]+[expected[i]]+expected[i:]))["ok"]
    print("KODI_WIIU_CHARSET_STATIC_PATCHED_CLASSIFIER_SELF_TEST_PASS")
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
    result["status"]="GUEST_CHARSET_STATIC_PASS" if result["ok"] else "GUEST_CHARSET_STATIC_FAIL"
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
