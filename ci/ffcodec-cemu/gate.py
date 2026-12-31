#!/usr/bin/env python3
"""Gate FFCodec moderno su Cemu 2.6 (HLE, non ASIC)."""
import argparse
import json
import re
from pathlib import Path
import tempfile
import importlib.util
# Carica il launcher condiviso dal percorso verificato del repository.
spec=importlib.util.spec_from_file_location("gate0_launcher",
    Path(__file__).resolve().parents[1]/"cemu"/"gate.py")
gate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

RPX_BYTES = 1052552
PREFIX = "KODI_WIIU_FFCODEC_"
EXIT = "The title terminated the process by calling coreinit.exit(0)"
ORACLE = (
    "2f363f3a/3d5fa1e3/22439648",
    "102573f0/d316c2e2/b144c407",
    "fb49a407/62e49376/362b0468",
    "4928363f/8fd948ca/a74cff5f",
    "bfa067d9/174a3cb5/066219e4",
    "84612307/76e5c85b/68aec7e2",
    "8b721252/e7d1e699/dc83a9bf",
    "db0b7f3d/2ab1dd0e/790bfd51",
)
PASS = PREFIX + "PASS rc=0 (HLE wrapper, not ASIC proof)"
FAIL = PREFIX + "FAIL rc=1 (HLE wrapper, not ASIC proof)"
EXPECTED = [PREFIX+"ABI ppc32 big_endian version=3933028 named_both=1"]
for mode in range(2):
    if mode:
        EXPECTED.append(PREFIX+"SEEK discarded_packets=3")
    for i,crc in enumerate(ORACLE):
        pts=-9223372036854775808 if i==4 else mode*90000+i*3607
        EXPECTED.append(PREFIX+f"FRAME mode={mode} index={i} pts={pts} crc={crc} metadata=1")
    EXPECTED.append(PREFIX+f"DRAIN mode={mode} sent=8 before={3 if mode else 8} after=8 eagain=EVIDENCE")
    EXPECTED.append(PREFIX+f"HELD mode={mode} after_flush=1 after_close=1")
EXPECTED.append(PASS)

def normalize_markers(markers):
    result=[]
    for line in markers:
        m=re.fullmatch(PREFIX+r"DRAIN mode=([01]) sent=8 before=(\d+) after=8 eagain=(\d+)",line)
        if m:
            mode,before,count=map(int,m.groups())
            # EAGAIN realmente raggiunto in modalità immediata; la modalità
            # differita può accettare tutti i packet senza pressione.
            if before==(3 if mode else 8) and (mode or count>=1):
                line=line.rsplit("=",1)[0]+"=EVIDENCE"
        elif line.startswith(PREFIX+"DRAIN "):
            line="INVALID_DRAIN_MARKER"
        result.append(line)
    return result

def classify(log):
    # Soltanto console guest, non stdout host o stringhe incorporate nel RPX.
    markers = []
    terminal_lines = []
    exit_lines = []
    for i, line in enumerate(log.splitlines()):
        if "[OSConsole] " in line:
            value = line.split("[OSConsole] ", 1)[1].strip()
            if value.startswith(PREFIX):
                markers.append(value)
                if value in (PASS, FAIL):
                    terminal_lines.append((i,value))
        elif "The title terminated the process by calling coreinit.exit(" in line:
            exit_lines.append((i,line.strip()))
    result = {"markers": markers, "terminal": None, "status": "NO_GUEST_TERMINAL",
              "guest_exit": [l for _,l in exit_lines]}
    if not terminal_lines:
        return result
    if len(terminal_lines)!=1 or terminal_lines[0][1]!=PASS:
        result.update(status="GUEST_FAIL_OR_AMBIGUOUS", terminal="FAIL")
        return result
    if normalize_markers(markers) != EXPECTED:
        result.update(status="GUEST_ORACLE_MISMATCH", terminal="FAIL")
        return result
    if not exit_lines:
        # Non arrestare Cemu quando stampa PASS ma prima di uscire davvero.
        result["status"]="WAITING_FOR_GUEST_EXIT"
        return result
    pos, msg = exit_lines[0]
    if len(exit_lines)==1 and pos>terminal_lines[0][0] and msg.endswith(EXIT):
        result.update(status="GUEST_CORE_PASS", terminal="PASS", cycles=2, frames=16)
    else:
        result.update(status="GUEST_EXIT_MISMATCH", terminal="FAIL")
    return result

def verify_artifact(artifact, sha, rpx_sha):
    p=artifact/"kodi-wiiu-ffcodec-gate.rpx"
    data=p.read_bytes()
    if len(data)!=RPX_BYTES or data[:6]!=b"\x7fELF\x01\x02" or data[16:20]!=b"\xfe\x01\x00\x14":
        raise ValueError("RPX non corrispondente al formato/dimensione del build fissato")
    if gate.hash_file(p)!=rpx_sha:
        raise ValueError("RPX SHA256 diverso dal pin esterno")
    if (artifact/"source-commit.txt").read_text().splitlines()!=[sha]:
        raise ValueError("Commit sorgente diverso dal pin esterno")
    if (artifact/"SHA256SUMS").read_text().splitlines().count(rpx_sha+"  "+p.name)!=1:
        raise ValueError("Manifest RPX incoerente")
    return p

def self_test():
    # Test classificatore, NON evidenza del guest.
    def log(lines, exit_line=EXIT):
        return "\n".join("[12:00:00] [OSConsole] "+l.replace("eagain=EVIDENCE","eagain=1") for l in lines)+"\n"+exit_line
    assert classify(log(EXPECTED))["status"]=="GUEST_CORE_PASS"
    assert classify(log(EXPECTED, ""))["status"]=="WAITING_FOR_GUEST_EXIT"
    assert classify(log(EXPECTED, EXIT.replace("(0)","(1)")))["status"]=="GUEST_EXIT_MISMATCH"
    assert classify(log(EXPECTED+EXPECTED[-1:]))["status"]=="GUEST_FAIL_OR_AMBIGUOUS"
    for i in range(len(EXPECTED)):
        assert classify(log(EXPECTED[:i]+EXPECTED[i+1:]))["status"]!="GUEST_CORE_PASS"
    bad=list(EXPECTED);bad[1]=bad[1].replace(ORACLE[0],"0/0/0")
    assert classify(log(bad))["status"]=="GUEST_ORACLE_MISMATCH"
    assert classify(log(EXPECTED).replace("before=8 after=8 eagain=1","before=8 after=8 eagain=0"))["status"]=="GUEST_ORACLE_MISMATCH"
    assert classify("\n".join(EXPECTED)+"\n"+EXIT)["status"]=="NO_GUEST_TERMINAL"
    assert classify(EXIT+"\n"+log(EXPECTED,""))["status"]=="GUEST_EXIT_MISMATCH"
    print("KODI_WIIU_FFCODEC_CLASSIFIER_HOST_TEST_PASS (solo classificatore)")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    for x in ("cemu","artifact","output"):
        p.add_argument("--"+x,type=Path)
    p.add_argument("--source")
    p.add_argument("--rpx-sha")
    a=p.parse_args()
    if a.self_test:
        self_test()
        return
    if not all((a.cemu,a.artifact,a.output,a.source,a.rpx_sha)):
        p.error("specificare tutti i pin e directory")
    cemu=a.cemu.resolve()
    if cemu.stat().st_size!=gate.CEMU_BYTES or gate.hash_file(cemu)!=gate.CEMU_SHA:
        raise ValueError("AppImage non verificata")
    rpx=verify_artifact(a.artifact.resolve(),a.source,a.rpx_sha)
    a.output.mkdir(parents=True,exist_ok=True)
    # Riusa esclusivamente launcher/configurazione di Gate0; il classificatore
    # specifico vive in questo processo, non modifica il file Gate0.
    gate.classify=classify
    icds=list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    modes=["vulkan","opengl"] if len(icds)==1 else ["opengl"]
    results=[]
    with tempfile.TemporaryDirectory(prefix="cemu-ffcodec-") as temp:
        for mode in modes:
            result=gate.attempt(mode,cemu,rpx,a.output,120,Path(temp),
                                icds[0] if len(icds)==1 else None)
            results.append(result)
            # Fallback renderer consentito solo prima dell'esecuzione guest.
            if result["status"]=="GUEST_CORE_PASS" or result["markers"] or result["guest_exit"]:
                break
    outcome={"release":"v2.6","cemu_sha256":gate.CEMU_SHA,
             "rpx_sha256":a.rpx_sha,"source":a.source,"attempts":results,
             "ffcodec_hle_pass":any(r["status"]=="GUEST_CORE_PASS" for r in results)}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if outcome["ffcodec_hle_pass"] else 1)

if __name__=="__main__":
    main()
