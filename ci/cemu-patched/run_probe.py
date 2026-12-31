#!/usr/bin/env python3
"""Prove Cemu sperimentale contro i cinque RPX immutati del run stock.
I due casi taken verificano solo il comportamento fail-closed HLE."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from verify_package import verify

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"cemu-trap"))
import probe as stock

SOURCE="c890d93e62c3c3b7c583edcafd08067c353b9df5"
PINS={
    "control":("344b33a76bdae7fbf278962c96923c9d1b588a1c3f70b8be303671b9fa9277ff",50732),
    "tw":("51a04cb014e5bd2c4b0eff8976c2f5cb9dbffa1e3f8e0f058e1151052b6a2f17",50768),
    "twi":("0297d5e674103bc09b051ecea1fa6917d5bc5ae1d3d5e237701f1d95ca9bdc12",50758),
    "tw_taken":("461124a6d3fe45f91455a3319f3697cbe9526dbcbb9d9f8ae020f829974570b9",50749),
    "twi_taken":("65987708ac8e79232d116b059b0237824ef94fe5c42f978460a10889c1bba63e",50735)
}
TAKEN={
    "tw_taken":("02000258","7c8a4808"),
    "twi_taken":("02000254","0c890000"),
}

def verify_probe(root,case):
    p=(root/f"{case}.rpx").resolve()
    data=p.read_bytes()
    sha=hashlib.sha256(data).hexdigest()
    if (sha,len(data))!=PINS[case] or data[:6]!=b"\x7fELF\x01\x02" or data[16:20]!=b"\xfe\x01\x00\x14":
        raise ValueError("RPX non corrisponde al run immutato")
    if (root/"SHA256SUMS").read_text().splitlines().count(f"{sha}  {p.name}")!=1:
        raise ValueError("Manifesto RPX non corrispondente")
    if [l for l in (root/"source.txt").read_text().splitlines() if l.startswith("source=")]!=["source="+SOURCE]:
        raise ValueError("Commit RPX non corrispondente")
    return p,sha

def classify(log,case,mode,reason,stopped,returncode):
    result=stock.classify(log,case,mode,reason)
    if case not in TAKEN:
        if result["status"]=="PASS" and not stopped and returncode!=0:
            result["status"]="GUEST_PASS_HOST_CRASH"
        return result
    pc,opcode=TAKEN[case]
    diag=f"CEMU_PPC_TRAP_TAKEN HLE pc=0x{pc} opcode=0x{opcode}; guest program exception dispatch unsupported"
    rows=log.splitlines()
    markers=[(i,s) for i,s in enumerate(rows) if "[OSConsole] "+stock.MARKER in s]
    diags=[i for i,s in enumerate(rows) if s.endswith(diag)]
    lhs,rhs=stock.OPERANDS[case]
    expected=[f"BEGIN case={case}",f"BEFORE case={case} lhs={lhs} rhs={rhs}"]
    # Handler POSIX upstream: SIGABRT can produce rc=1 after logging
    # "Error: signal 6:". rc=1 alone is not evidence.
    signal6=[i for i,line in enumerate(rows) if line.endswith("Error: signal 6:")]
    abort_verified=(returncode==-signal.SIGABRT or (returncode==1 and
                    len(signal6)==1 and len(diags)==1 and signal6[0]>diags[0]))
    explicit=(result["mode_verified"] and result["guest_markers"]==expected
              and len(markers)==2 and len(diags)==1 and diags[0]>markers[-1][0]
              and not result["actual_exit0"] and stock.EXIT0 not in log
              and reason=="EMULATOR_EXITED" and not stopped and abort_verified)
    result["status"]="TAKEN_FAIL_CLOSED_CONFIRMED" if explicit else "TAKEN_FAIL_CLOSED_UNVERIFIED"
    result["guest_program_exception_callback_verified"]=False
    result["explicit_hle_abort_verified"]=bool(explicit)
    return result

def run(a):
    package=a.package.resolve()
    sha_cemu=verify(package)
    rpx,sha=verify_probe(a.artifact.resolve(),a.case)
    icd=list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    if len(icd)!=1:
        raise ValueError("Mesa Lavapipe assente/ambiguo")
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    (output/"input-proof.json").write_text(json.dumps(
       dict(cemu_sha256=sha_cemu,rpx_sha256=sha,source=SOURCE,case=a.case,mode=a.mode),indent=2))
    with tempfile.TemporaryDirectory(prefix="cemu-patched-trap-") as temp:
        state=Path(temp)
        # Portable è supportato dalla DeterminePaths Linux upstream.
        # Copia temporanea: MAI stato dell'emulatore nel package/cache.
        work=state/"package"
        shutil.copytree(package,work)
        cemu=work/"Cemu"
        cemu.chmod(0o755)
        portable=work/"portable"
        portable.mkdir()
        stock.gate.configure(portable/"settings.xml","vulkan")
        log=portable/"log.txt"
        env={k:os.environ[k] for k in ("PATH","DISPLAY","XAUTHORITY","LANG","LC_ALL") if k in os.environ}
        for key,name in (("HOME","home"),("XDG_CONFIG_HOME","config"),("XDG_DATA_HOME","data"),
                         ("XDG_CACHE_HOME","cache"),("XDG_RUNTIME_DIR","runtime"),("TMPDIR","tmp")):
            path=state/name
            path.mkdir(mode=0o700)
            env[key]=str(path)
        env.update({"GDK_BACKEND":"x11","LIBGL_ALWAYS_SOFTWARE":"1","MESA_LOADER_DRIVER_OVERRIDE":"llvmpipe",
                    "VK_DRIVER_FILES":str(icd[0]),"VK_ICD_FILENAMES":str(icd[0])})
        mlc=state/"mlc"
        mlc.mkdir()
        pulse_socket=state/"pulse.sock"
        env["PULSE_SERVER"]="unix:"+str(pulse_socket)
        host_path=output/"host-console.log"
        with (output/"pulse.log").open("wb") as stream:
            pulse=subprocess.Popen(["pulseaudio","-n","--daemonize=no","--exit-idle-time=-1",
               "--log-target=stderr","--load=module-native-protocol-unix socket="+str(pulse_socket),
               "--load=module-null-sink sink_name=cemu_null rate=48000 channels=2"],
               env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
            try:
                for _ in range(30):
                    if pulse_socket.exists() or pulse.poll() is not None:
                        break
                    time.sleep(.1)
                cmd=[str(cemu),"--game",str(rpx),"--mlc",str(mlc)]
                if a.mode=="interp":
                    cmd.append("--force-interpreter")
                with host_path.open("wb") as host:
                    proc=subprocess.Popen(cmd,cwd=work,env=env,stdout=host,stderr=subprocess.STDOUT,start_new_session=True)
                    reason="TIMEOUT"
                    deadline=time.monotonic()+a.seconds
                    try:
                        while time.monotonic()<deadline:
                            if any(p.is_file() and p.stat().st_size>stock.MAX_LOG for p in (log,host_path)):
                                reason="LOG_LIMIT"
                                break
                            log_text=stock.bounded_read(log)
                            # Non interrompere un caso taken: deve terminare
                            # autonomamente con SIGABRT dopo il log esplicito.
                            if a.case not in TAKEN and stock.EXIT0 in log_text:
                                reason="GUEST_TERMINAL"
                                break
                            if proc.poll() is not None:
                                reason="EMULATOR_EXITED"
                                break
                            time.sleep(.25)
                    finally:
                        stopped=stock.gate.stop_process(proc)
                    log_text=stock.bounded_read(log)
                    (output/"cemu-log.txt").write_text(log_text)
                if host_path.stat().st_size>stock.MAX_LOG:
                    host_path.write_text(stock.bounded_read(host_path))
                result=classify(log_text,a.case,a.mode,reason,stopped,proc.returncode)
                result.update(host_stopped_by_harness=stopped,host_process_rc=proc.returncode,
                              rpx_sha256=sha,cemu_sha256=sha_cemu,source=SOURCE)
            finally:
                stock.gate.stop_process(pulse)
    (output/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    ok="TAKEN_FAIL_CLOSED_CONFIRMED" if a.case in TAKEN else "PASS"
    return result["status"]==ok

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--package",type=Path,required=True)
    p.add_argument("--artifact",type=Path,required=True)
    p.add_argument("--case",choices=PINS,required=True)
    p.add_argument("--mode",choices=["jit","interp"],required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--seconds",type=int,default=90,choices=range(45,181))
    raise SystemExit(0 if run(p.parse_args()) else 1)

if __name__=="__main__":
    main()
