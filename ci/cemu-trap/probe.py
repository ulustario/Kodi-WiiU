#!/usr/bin/env python3
"""Microprobe CPU: Cemu ufficiale, senza asset/firmware. Timeout non è PASS."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cemu"))
import gate

MARKER = "KODI_TRAP_PROBE "
DISABLED = "Recompiler disabled. Command line --force-interpreter was passed"
INITIALIZED = "Recompiler initialized"
EXIT0 = "The title terminated the process by calling coreinit.exit(0)"
MAX_LOG = 8 * 1024 * 1024
OPERANDS = {
    "control": (1, 2147483647), "tw": (1, 2147483647), "twi": (1, 0),
    "tw_taken": (1, 1), "twi_taken": (0, 0),
}

def classify(log, case, mode, reason):
    lhs, rhs = OPERANDS[case]
    expected = [
        f"BEGIN case={case}", f"BEFORE case={case} lhs={lhs} rhs={rhs}",
        f"AFTER case={case}", f"PASS case={case} rc=0",
    ]
    rows = log.splitlines()
    markers = [(i, s.split("[OSConsole] ", 1)[1][len(MARKER):].strip())
               for i, s in enumerate(rows)
               if "[OSConsole] " + MARKER in s]
    messages = [m for _, m in markers]
    positions = [i for i, s in enumerate(rows) if DISABLED in s]
    initialized = [i for i, s in enumerate(rows) if INITIALIZED in s]
    mode_ok = bool(markers and
                   ((mode == "interp" and len(positions) == 1 and
                     positions[0] < markers[0][0] and not initialized) or
                    (mode == "jit" and len(initialized) == 1 and
                     initialized[0] < markers[0][0] and not positions)))
    actual_exit = [i for i, s in enumerate(rows) if EXIT0 in s]
    exit_ok = bool(markers and len(actual_exit) == 1 and actual_exit[0] > markers[-1][0])
    status = "INCOMPLETE"
    if case.endswith("_taken"):
        # Non esiste un oracle di eccezione CafeOS in Cemu 2.6. Non
        # attribuire un'eccezione ad un hang o a un host crash.
        status = "TAKEN_TRAP_CONTINUED" if any("ERROR_TAKEN_CONTINUED" in s for s in messages) else "TAKEN_TRAP_UNVERIFIED"
    elif messages == expected and mode_ok and exit_ok and reason != "LOG_LIMIT":
        status = "PASS"
    elif messages == expected[:2] and mode_ok:
        status = "NO_PROGRESS_AFTER_PROBE"
    elif not mode_ok:
        status = "MODE_OR_GUEST_UNVERIFIED"
    else:
        status = "INCOMPLETE_OR_WRONG_ORACLE"
    return dict(case=case, mode=mode, mode_verified=mode_ok, guest_markers=messages,
                actual_exit0=exit_ok, harness_reason=reason, status=status)

def bounded_read(path):
    if not path.is_file():
        return ""
    with path.open("rb") as f:
        if path.stat().st_size <= MAX_LOG:
            return f.read().decode(errors="replace")
        prefix = f.read(MAX_LOG // 2)
        f.seek(-MAX_LOG // 2, os.SEEK_END)
        return (prefix + b"\n[HARNESS: LOG TRUNCATED]\n" + f.read()).decode(errors="replace")

def run(a):
    cemu = a.cemu.resolve()
    if cemu.stat().st_size != gate.CEMU_BYTES or gate.hash_file(cemu) != gate.CEMU_SHA:
        raise ValueError("Pacchetto Cemu non verificato")
    rpx = (a.artifact / f"{a.case}.rpx").resolve()
    data = rpx.read_bytes()
    if data[:6] != b"\x7fELF\x01\x02" or data[16:20] != b"\xfe\x01\x00\x14":
        raise ValueError("RPX non valido")
    sha = hashlib.sha256(data).hexdigest()
    if (a.artifact / "SHA256SUMS").read_text().splitlines().count(f"{sha}  {rpx.name}") != 1:
        raise ValueError("Hash RPX non verificato")
    if not re.fullmatch(r"[a-f0-9]{40}", a.source) or [l for l in
        (a.artifact / "source.txt").read_text().splitlines() if l.startswith("source=")] != ["source="+a.source]:
        raise ValueError("Sorgente RPX non verificato")
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output / "input-proof.json").write_text(json.dumps(
        dict(source=a.source, sha256=sha, size=len(data), case=a.case, mode=a.mode,
             cemu_sha256=gate.CEMU_SHA), indent=2))
    icd = list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    if len(icd) != 1:
        raise ValueError("Mesa Lavapipe assente/ambiguo")
    with tempfile.TemporaryDirectory(prefix="cemu-trap-") as temp:
        state = Path(temp)
        env = {k: os.environ[k] for k in ("PATH","DISPLAY","XAUTHORITY","LANG","LC_ALL") if k in os.environ}
        for key, name in (("HOME","home"),("XDG_CONFIG_HOME","config"),("XDG_DATA_HOME","data"),
                          ("XDG_CACHE_HOME","cache"),("XDG_RUNTIME_DIR","runtime"),("TMPDIR","tmp")):
            path = state / name
            path.mkdir(mode=0o700)
            env[key] = str(path)
        env.update({"GDK_BACKEND":"x11","APPIMAGE_EXTRACT_AND_RUN":"1","LIBGL_ALWAYS_SOFTWARE":"1",
                    "MESA_LOADER_DRIVER_OVERRIDE":"llvmpipe","VK_DRIVER_FILES":str(icd[0]),
                    "VK_ICD_FILENAMES":str(icd[0])})
        settings = Path(env["XDG_CONFIG_HOME"]) / "Cemu"
        settings.mkdir()
        gate.configure(settings / "settings.xml", "vulkan")
        log = Path(env["XDG_DATA_HOME"]) / "Cemu/log.txt"
        mlc = state / "mlc"
        mlc.mkdir()
        pulse_socket = state / "pulse.sock"
        env["PULSE_SERVER"] = "unix:"+str(pulse_socket)
        host_path = a.output / "host-console.log"
        with (a.output / "pulse.log").open("wb") as stream:
            pulse = subprocess.Popen(["pulseaudio","-n","--daemonize=no","--exit-idle-time=-1",
                   "--log-target=stderr","--load=module-native-protocol-unix socket="+str(pulse_socket),
                   "--load=module-null-sink sink_name=cemu_null rate=48000 channels=2"],
                   env=env, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                for _ in range(30):
                    if pulse_socket.exists() or pulse.poll() is not None:
                        break
                    time.sleep(.1)
                cmd = [str(cemu),"--game",str(rpx),"--mlc",str(mlc)]
                if a.mode == "interp":
                    cmd.append("--force-interpreter")
                with host_path.open("wb") as host:
                    proc = subprocess.Popen(cmd, env=env, stdout=host, stderr=subprocess.STDOUT, start_new_session=True)
                    reason = "TIMEOUT"
                    deadline = time.monotonic() + a.seconds
                    try:
                        while time.monotonic() < deadline:
                            if any(p.is_file() and p.stat().st_size > MAX_LOG for p in (log,host_path)):
                                reason = "LOG_LIMIT"
                                break
                            log_text = bounded_read(log)
                            if EXIT0 in log_text or "ERROR_TAKEN_CONTINUED" in log_text:
                                reason = "GUEST_TERMINAL"
                                break
                            if proc.poll() is not None:
                                reason = "EMULATOR_EXITED"
                                break
                            time.sleep(.25)
                    finally:
                        stopped = gate.stop_process(proc)
                    log_text = bounded_read(log)
                    (a.output / "cemu-log.txt").write_text(log_text)
                if host_path.stat().st_size > MAX_LOG:
                    host_text = bounded_read(host_path)
                    host_path.write_text(host_text)
                result = classify(log_text, a.case, a.mode, reason)
                result.update(host_stopped_by_harness=stopped, host_process_rc=proc.returncode,
                              rpx_sha256=sha, source=a.source)
                if result["status"] == "PASS" and not stopped and proc.returncode != 0:
                    result["status"] = "GUEST_PASS_HOST_CRASH"
            finally:
                gate.stop_process(pulse)
    (a.output / "summary.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    return result["status"] == "PASS"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cemu", type=Path, required=True)
    p.add_argument("--artifact", type=Path, required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--case", choices=OPERANDS, required=True)
    p.add_argument("--mode", choices=["jit","interp"], required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--seconds", type=int, default=75, choices=range(30,121))
    raise SystemExit(0 if run(p.parse_args()) else 1)

if __name__ == "__main__":
    main()
