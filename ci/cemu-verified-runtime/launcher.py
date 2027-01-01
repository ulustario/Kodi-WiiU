#!/usr/bin/env python3
"""Launcher comune per il solo package Cemu sperimentale già verificato.
Non decide il PASS guest: ogni chiamante conserva il proprio oracle originale."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-patched"))
from verify_package import verify
sys.path.insert(0,str(CI/"cemu-trap"))
import probe as cpu_probe

PROBE_RUN=52970184854
PROBE_COMMIT="65b843537e458d2c490b1358cc0a4e088ce6e811"
PACKAGE_ARTIFACT=18332008992
PACKAGE_BYTES=52522992
CEMU_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
MANIFEST_SHA="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"

def verify_patched_package(package):
    package=Path(package).resolve()
    sha=verify(package)
    manifest=hashlib.sha256((package/"SHA256SUMS").read_bytes()).hexdigest()
    if sha!=CEMU_SHA or manifest!=MANIFEST_SHA:
        raise ValueError("Provider sperimentale non corrisponde al package esterno verificato")
    return sha,manifest

def mode_verified(log,mode,first_guest_marker):
    rows=log.splitlines()
    markers=[i for i,line in enumerate(rows) if "[OSConsole] " in line and first_guest_marker(line)]
    disabled=[i for i,line in enumerate(rows) if cpu_probe.DISABLED in line]
    initialized=[i for i,line in enumerate(rows) if cpu_probe.INITIALIZED in line]
    return bool(markers and
        ((mode=="interp" and len(disabled)==1 and disabled[0]<markers[0] and not initialized)
         or (mode=="jit" and len(initialized)==1 and initialized[0]<markers[0] and not disabled)))


# Only this controlled, generated, non-musical SD fixture set is accepted by the
# optional file gate; existing callers get no SD data and unchanged behavior.
LOCAL_FILE_SD_FIXTURE={
    "sample.mp4":(10061,"6c0b60742cb199f82d435c61f5524b6c3e76b6d4e0d082ddb687ddcd4cd2dbbb"),
    "tiny.mp4":(4,"8950abfda7b727630760dd35bcf5c3daa7631aff223a90f7728c0d2521dde10c"),
    "malformed.mp4":(64,"be4d3ed1fc5f5cfa00735b28605a975f3293fa235d23abb1d9dea380fba0fb87"),
    "oversize.mp4":(16777217,"1003b1b5dc078189799a1216ce0f9fbcebb94e8b6b83c58c4b03345f07f94ced"),
}
def prepare_local_file_sd(source,portable):
    source=Path(source)
    if source.is_symlink() or not source.is_dir():
        raise ValueError("SD fixture directory non valida")
    if {p.name for p in source.iterdir()}!=set(LOCAL_FILE_SD_FIXTURE):
        raise ValueError("SD fixture set non corrispondente")
    def check(p,size,digest):
        if p.is_symlink() or not p.is_file() or p.stat().st_size!=size or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError("SD fixture bytes non corrispondenti: "+p.name)
    for n,(size,digest) in LOCAL_FILE_SD_FIXTURE.items():check(source/n,size,digest)
    target=portable/"sdcard"
    target.mkdir()
    for n,(size,digest) in LOCAL_FILE_SD_FIXTURE.items():
        shutil.copyfile(source/n,target/n)
        check(target/n,size,digest)
    return {n:{"bytes":size,"sha256":digest} for n,(size,digest) in LOCAL_FILE_SD_FIXTURE.items()}

def run_guest(package,rpx,output,mode,seconds,done,*,on_poll=None,capture=False,sd_content=None):
    """Esegue il binario verificato con directory portable temporanea.
    done(log) decide solo se fermare il processo dopo terminale; l'oracle
    verifica successivamente log completo, backend e host returncode."""
    if mode not in ("jit","interp") or not 30<=seconds<=900:
        raise ValueError("Modalità/timeout launcher non validi")
    package=Path(package).resolve()
    rpx=Path(rpx).resolve()
    output=Path(output).resolve()
    cemu_sha,manifest_sha=verify_patched_package(package)
    icd=list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    if len(icd)!=1:
        raise ValueError("Mesa Lavapipe assente/ambiguo")
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cemu-verified-") as temp:
        state=Path(temp)
        work=state/"package"
        # Stessa modalità portable dei dieci probe effettivi. Non si
        # scrivono settings, MLC o cache nel package condiviso.
        shutil.copytree(package,work)
        cemu=work/"Cemu"
        cemu.chmod(0o755)
        portable=work/"portable"
        portable.mkdir()
        if sd_content is not None:
            sd_proof=prepare_local_file_sd(sd_content,portable)
            (output/"sd-fixture-proof.json").write_text(json.dumps(sd_proof,indent=2))
        cpu_probe.gate.configure(portable/"settings.xml","vulkan")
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
                if mode=="interp":
                    cmd.append("--force-interpreter")
                with host_path.open("wb") as host:
                    proc=subprocess.Popen(cmd,cwd=work,env=env,stdout=host,stderr=subprocess.STDOUT,start_new_session=True)
                    reason="TIMEOUT"
                    deadline=time.monotonic()+seconds
                    try:
                        while time.monotonic()<deadline:
                            if any(p.is_file() and p.stat().st_size>cpu_probe.MAX_LOG for p in (log,host_path)):
                                reason="LOG_LIMIT"
                                break
                            log_text=cpu_probe.bounded_read(log)
                            if on_poll is not None:
                                on_poll(log_text,env)
                            if done(log_text):
                                reason="GUEST_TERMINAL"
                                break
                            if proc.poll() is not None:
                                reason="EMULATOR_EXITED"
                                break
                            time.sleep(.25)
                        if capture:
                            cpu_probe.gate.capture(output/"screen-final.png",env)
                    finally:
                        stopped=cpu_probe.gate.stop_process(proc)
                        log_text=cpu_probe.bounded_read(log)
                        (output/"cemu-log.txt").write_text(log_text)
                if host_path.stat().st_size>cpu_probe.MAX_LOG:
                    host_path.write_text(cpu_probe.bounded_read(host_path))
                return dict(log=log_text,harness_reason=reason,host_stopped_by_harness=stopped,
                            host_process_rc=proc.returncode,cemu_sha256=cemu_sha,manifest_sha256=manifest_sha)
            finally:
                cpu_probe.gate.stop_process(pulse)
