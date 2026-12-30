#!/usr/bin/env python3
"""Cemu 2.6: esegue il Gate0 RPX originale, osserva solo OSReport del guest."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET

CEMU_SHA = "0c20c4aeb800bb13d9bab9474ef45a6f8fcde6402cad9b32ac2a1bbd03186313"
CEMU_BYTES = 61423960
# Cemu v2.6 CoreinitLogging=17, UnsupportedAPI=2, APIErrors=61.
LOG_MASK = (1 << 17) | (1 << 2) | (1 << 61)
PREFIX = "KODI_WIIU_GATE0_"

def hash_file(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def verify_artifact(artifact, sha, rp_sha):
    if not re.fullmatch(r"[a-f0-9]{40}", sha) or not re.fullmatch(r"[a-f0-9]{64}", rp_sha):
        raise ValueError("Source commit o hash RPX non valido")
    rpx = artifact / "kodi-wiiu-gate0.rpx"
    data = rpx.read_bytes()
    if data[:6] != b"\x7fELF\x01\x02" or data[16:20] != b"\xfe\x01\x00\x14":
        raise ValueError("Non RPX ELF32 big-endian PowerPC tipo FE01")
    if hash_file(rpx) != rp_sha:
        raise ValueError("Hash RPX differisce dal pin esterno")
    checksum = (artifact / "SHA256SUMS").read_text().splitlines()
    if checksum.count(rp_sha + "  kodi-wiiu-gate0.rpx") != 1:
        raise ValueError("Manifest hash RPX incoerente")
    inventory = (artifact / "toolchain-inventory.txt").read_text().splitlines()
    if [l for l in inventory if l.startswith("source=")] != ["source="+sha]:
        raise ValueError("Provenienza sorgente RPX non corrisponde")
    return rpx

def guest_markers(log):
    # Le stringhe nel log host non sono prova di esecuzione.
    # Cemu coreinit_Misc.cpp scrive le righe OSReport come [OSConsole].
    return [l.split("[OSConsole] ", 1)[1].strip()
            for l in log.splitlines() if "[OSConsole] " in l
            and l.split("[OSConsole] ", 1)[1].startswith(PREFIX)]

def classify(log):
    lines = guest_markers(log)
    def matches(suffix):
        return [re.fullmatch(PREFIX + suffix, l) for l in lines
                if re.fullmatch(PREFIX + suffix, l)]
    def nums(suffix):
        m = matches(suffix)
        return tuple(map(int, m[-1].groups())) if m else None
    terminals = matches(r"CORE_(PASS|FAIL|INCOMPLETE) rc=([012]) \(not physical audio/video proof\)")
    result = {"markers": lines, "terminal": None, "status": "NO_GUEST_TERMINAL"}
    if not terminals:
        if matches(r"GFX_FAIL .*"):
            result["status"] = "GUEST_GRAPHICS_FAILURE_NO_TERMINAL"
        return result
    terminal, rc = terminals[-1].groups()
    result["terminal"] = {"kind": terminal, "rc": int(rc)}
    if len(terminals) != 1:
        result["status"] = "AMBIGUOUS_GUEST_TERMINAL"
        return result
    if terminal != "PASS" or rc != "0":
        result["status"] = "GUEST_" + terminal
        return result
    abi = bool(matches(r"ABI ppc32 big_endian"))
    surfaces = nums(r"SURFACES tv=(\d+)x(\d+) drc=(\d+)x(\d+)")
    video = nums(r"VIDEO frames=(\d+) swaps=(\d+) flips=(\d+) submitted=(\d+)")
    ax = nums(r"AX_INIT owned=(\d+) shared=(\d+) rate=(\d+) samples=(\d+) callback=(\d+)")
    clock = nums(r"AX_CLOCK callbacks=(\d+) cleanup_ok=(\d+)")
    cleanup = nums(r"CLEANUP resources_released=(\d+) normal_exit=(\d+)")
    touch = matches(r"TOUCH valid_read=(\d+) down=(\d+) up=(\d+) (OBSERVED|NOT_VERIFIED)")
    result["evidence"] = {"abi": abi, "surfaces": surfaces, "video": video, "ax": ax,
                          "clock": clock, "cleanup": cleanup,
                          "touch": touch[-1].groups() if touch else None}
    good = (abi and surfaces and surfaces[0] > 0 and surfaces[1] > 0 and surfaces[2:] == (854,480)
            and video and video[0] >= 120 and video[1] >= 119 and video[2] >= 118 and video[3] == 1
            and ax and ax[2] == 48000 and ax[3] > 0 and ax[4] == 1
            and clock and clock[0] > 0 and clock[1] == 1
            and cleanup == (1,1) and not matches(r"GFX_FAIL .*"))
    result["status"] = "GUEST_CORE_PASS" if good else "GUEST_PASS_MARKER_INCOMPLETE_EVIDENCE"
    return result

def capture(path, env):
    try:
        # Screenshot dell'intero Xvfb, diagnostico: non equivale a verifica pixel.
        subprocess.run(["import", "-window", "root", str(path)], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8, check=True)
    except (subprocess.SubprocessError, OSError):
        pass

def stop_process(proc):
    if proc.poll() is not None:
        return False
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait(timeout=8)
    except ProcessLookupError:
        proc.wait(timeout=8)
    return True

def read_log(path):
    return path.read_text(errors="replace") if path.is_file() else ""

def configure(path, backend):
    root = ET.Element("content")
    values = {"logflag":str(LOG_MASK), "check_update":"false", "use_discord_presence":"false",
              "gp_download":"true", "vk_warning":"true", "feral_gamemode":"false",
              "play_boot_sound":"false", "open_pad":"true"}
    for k,v in values.items():
        ET.SubElement(root,k).text=v
    g = ET.SubElement(root,"Graphic")
    ET.SubElement(g,"api").text="1" if backend=="vulkan" else "0"
    ET.SubElement(g,"VSync").text="0"
    ET.SubElement(g,"AsyncCompile").text="false"
    a = ET.SubElement(root,"Audio")
    ET.SubElement(a,"api").text="3"  # Cubeb su Linux; sink software, non audio fisico.
    ET.SubElement(a,"TVDevice").text="default"
    ET.SubElement(a,"TVVolume").text="0"
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)

def attempt(backend, cemu, rpx, out, seconds, scratch, icd):
    dst = out / backend
    dst.mkdir(parents=True, exist_ok=False)
    state = scratch / backend
    state.mkdir()
    # Nessun token, credenziale GitHub o profilo personale nel processo Cemu.
    env = {k: os.environ[k] for k in ("PATH","DISPLAY","XAUTHORITY","LANG","LC_ALL") if k in os.environ}
    for key, name in (("HOME","home"),("XDG_CONFIG_HOME","config"),("XDG_DATA_HOME","data"),
                      ("XDG_CACHE_HOME","cache"),("XDG_RUNTIME_DIR","runtime"),("TMPDIR","tmp")):
        path = state / name
        path.mkdir(mode=0o700)
        env[key]=str(path)
    env.update({"GDK_BACKEND":"x11","APPIMAGE_EXTRACT_AND_RUN":"1","LIBGL_ALWAYS_SOFTWARE":"1",
                "MESA_LOADER_DRIVER_OVERRIDE":"llvmpipe"})
    if backend == "vulkan":
        env["VK_DRIVER_FILES"]=str(icd)
        env["VK_ICD_FILENAMES"]=str(icd)
    settings = Path(env["XDG_CONFIG_HOME"]) / "Cemu"
    settings.mkdir()
    configure(settings / "settings.xml",backend)
    log = Path(env["XDG_DATA_HOME"]) / "Cemu/log.txt"
    mlc = state / "mlc"
    mlc.mkdir()
    # PulseAudio privato con null sink 48 kHz. In caso di errore prosegue e lo
    # registra: il solo clock AX del guest non è prova di riproduzione.
    pulse_socket=state / "pulse.sock"
    env["PULSE_SERVER"]="unix:"+str(pulse_socket)
    with (dst/"pulse.log").open("wb") as stream:
        pulse=subprocess.Popen(["pulseaudio","-n","--daemonize=no","--exit-idle-time=-1",
            "--log-target=stderr","--load=module-native-protocol-unix socket="+str(pulse_socket),
            "--load=module-null-sink sink_name=cemu_null rate=48000 channels=2"],
            env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            for _ in range(30):
                if pulse_socket.exists() or pulse.poll() is not None:break
                time.sleep(0.1)
            if pulse_socket.exists():
                subprocess.run(["pactl","set-default-sink","cemu_null"],env=env,timeout=5,
                               stdout=stream,stderr=subprocess.STDOUT,check=False)
            with (dst/"host-console.log").open("wb") as host:
                probe=["vulkaninfo","--summary"] if backend=="vulkan" else ["glxinfo","-B"]
                try:
                    subprocess.run(probe, env=env, stdout=host, stderr=subprocess.STDOUT,timeout=20,check=False)
                except subprocess.SubprocessError as e:
                    host.write(("Renderer probe: "+str(e)+"\n").encode())
                host.flush()
                proc=subprocess.Popen([str(cemu),"--game",str(rpx),"--mlc",str(mlc)],
                                      env=env,stdout=host,stderr=subprocess.STDOUT,start_new_session=True)
                start=time.monotonic()
                screenshots=set()
                reason="TIMEOUT_NO_TERMINAL"
                try:
                    while True:
                        elapsed=time.monotonic()-start
                        result=classify(read_log(log))
                        if result["terminal"]:
                            reason="GUEST_TERMINAL_OBSERVED"
                            time.sleep(1.0) # consentire flush uscita guest
                            break
                        if proc.poll() is not None:
                            reason="EMULATOR_EXITED"
                            break
                        if elapsed >= seconds:break
                        for point in (8,20,45):
                            if elapsed>=point and point not in screenshots:
                                capture(dst/f"screen-{point}s.png",env);screenshots.add(point)
                        time.sleep(0.5)
                    capture(dst/"screen-final.png",env)
                finally:
                    stopped=stop_process(proc)
                    log_text=read_log(log)
                    (dst/"cemu-log.txt").write_text(log_text)
                result=classify(log_text)
                result.update({"backend":backend,"harness_reason":reason,
                               "host_process_rc":proc.returncode,"host_stopped_by_harness":stopped})
                # Non nascondere una caduta già avvenuta prima della chiusura del harness.
                if result["status"]=="GUEST_CORE_PASS" and not stopped and proc.returncode!=0:
                    result["status"]="GUEST_PASS_HOST_CRASH"
                (dst/"result.json").write_text(json.dumps(result,indent=2))
                return result
        finally:
            stop_process(pulse)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--cemu",type=Path,required=True)
    p.add_argument("--artifact",type=Path,required=True)
    p.add_argument("--source",required=True)
    p.add_argument("--rpx-sha",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--seconds",type=int,default=120)
    a=p.parse_args()
    if a.seconds<30 or a.seconds>180:
        p.error("seconds: 30..180")
    cemu=a.cemu.resolve()
    if cemu.stat().st_size!=CEMU_BYTES or hash_file(cemu)!=CEMU_SHA:
        raise SystemExit("Pacchetto Cemu non verificato")
    rpx=verify_artifact(a.artifact.resolve(),a.source,a.rpx_sha)
    a.output.mkdir(parents=True,exist_ok=True)
    icds=list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    modes=["vulkan","opengl"] if len(icds)==1 else ["opengl"]
    results=[]
    with tempfile.TemporaryDirectory(prefix="cemu-gate0-") as temp:
        for mode in modes:
            result=attempt(mode,cemu,rpx,a.output,a.seconds,Path(temp),icds[0] if len(icds)==1 else None)
            results.append(result)
            if result["status"]=="GUEST_CORE_PASS":
                break
            # Solo fallback grafico prima del terminale guest: un FAIL reale non si
            # nasconde facendo passare un altro backend. Un GFX_FAIL può giustificarlo.
            if result["terminal"] and not any(l.startswith(PREFIX+"GFX_FAIL ") for l in result["markers"]):
                break
    outcome={"release":"v2.6","cemu_sha256":CEMU_SHA,"rpx_sha256":a.rpx_sha,"source":a.source,
             "attempts":results,"guest_core_pass":any(r["status"]=="GUEST_CORE_PASS" for r in results)}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if outcome["guest_core_pass"] else 1)

if __name__=="__main__":
    main()
