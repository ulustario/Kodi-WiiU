#!/usr/bin/env python3
"""Gate demux MP4 locale + decoders FFCodec reali su Cemu 2.6."""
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

RPX_BYTES = 1311185
PREFIX = "KODI_WIIU_MP4_"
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
PASS = PREFIX + "PASS rc=0 (local demux HLE and software, not ASIC)"
FAIL = PREFIX + "FAIL rc=1 (local demux HLE and software, not ASIC)"
SIZES=(386,880,1043,1235,1268,1373,1500,1641)
def packet(hw,gen,i):
    return PREFIX+f"PACKET hw={hw} gen={gen} index={i} pts={i*3600} size={SIZES[i]} bytes=1"
def frame(hw,gen,i):
    return PREFIX+f"FRAME hw={hw} gen={gen} index={i} pts={i*3600} crc={ORACLE[i]} metadata=1"
def stream(hw):
    return PREFIX+f"STREAM hw={hw} frames=8 timebase=1/90000 duration=28800 extradata=37"
def seek_request(hw):
    return PREFIX+f"SEEK_REQUEST hw={hw} index=3 pts=10800"
def seek_ok(hw):
    return PREFIX+f"SEEK_OK hw={hw} avio_seek=1"
def oracle_ok(markers):
    pos=0
    def exact(value):
        nonlocal pos
        if pos>=len(markers) or markers[pos]!=value:return False
        pos+=1
        return True
    for hw in (1,0):
        if not exact(stream(hw)):return False
        for gen,start in ((0,0),(1,3)):
            if gen and not exact(seek_request(hw)):return False
            sent=got=start
            while pos<len(markers):
                l=markers[pos]
                if sent<8 and l==packet(hw,gen,sent):sent+=1
                elif got<sent and l==frame(hw,gen,got):got+=1
                else:break
                pos+=1
            if sent!=8 or got!=8 or pos>=len(markers):return False
            n=8-start
            m=re.fullmatch(PREFIX+rf"DRAIN hw={hw} gen={gen} sent={n} before=(\d+) after={n}",markers[pos])
            if not m:return False
            before=int(m[1])
            if (hw and before!=max(n-5,0)) or before<0 or before>n:return False
            pos+=1
            if gen and not exact(seek_ok(hw)):return False
        if pos>=len(markers):return False
        m=re.fullmatch(PREFIX+rf"HELD hw={hw} after_seek=1 after_close=1 io_reads=(\d+) io_seeks=(\d+) io_size=(\d+)",markers[pos])
        if not m or not all(int(x)>0 for x in m.groups()):return False
        pos+=1
    return exact(PASS) and pos==len(markers)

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
    if not oracle_ok(markers):
        result.update(status="GUEST_ORACLE_MISMATCH", terminal="FAIL")
        return result
    if not exit_lines:
        # Non arrestare Cemu quando stampa PASS ma prima di uscire davvero.
        result["status"]="WAITING_FOR_GUEST_EXIT"
        return result
    pos, msg = exit_lines[0]
    if len(exit_lines)==1 and pos>terminal_lines[0][0] and msg.endswith(EXIT):
        result.update(status="GUEST_CORE_PASS", terminal="PASS", cycles=4, frames=26)
    else:
        result.update(status="GUEST_EXIT_MISMATCH", terminal="FAIL")
    return result

def verify_artifact(artifact, sha, rpx_sha):
    p=artifact/"kodi-wiiu-ffcodec-mp4-gate.rpx"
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
    # Test classificatore, NON evidenza guest.
    lines=[]
    for hw in (1,0):
        lines.append(stream(hw))
        for gen,start in ((0,0),(1,3)):
            if gen:lines.append(seek_request(hw))
            for i in range(start,8):
                lines.append(packet(hw,gen,i))
                if not hw:lines.append(frame(hw,gen,i))
            if hw:
                lines.extend(frame(hw,gen,i) for i in range(start,8))
            n=8-start
            lines.append(PREFIX+f"DRAIN hw={hw} gen={gen} sent={n} before={max(n-5,0) if hw else n} after={n}")
            if gen:lines.append(seek_ok(hw))
        lines.append(PREFIX+f"HELD hw={hw} after_seek=1 after_close=1 io_reads=20 io_seeks=2 io_size=1")
    lines.append(PASS)
    def log(values,exit_line=EXIT):
        return "\n".join("[12:00:00] [OSConsole] "+l for l in values)+"\n"+exit_line
    assert classify(log(lines))["status"]=="GUEST_CORE_PASS"
    assert classify(log(lines,""))["status"]=="WAITING_FOR_GUEST_EXIT"
    assert classify(log(lines,EXIT.replace("(0)","(1)")))["status"]=="GUEST_EXIT_MISMATCH"
    for i in range(len(lines)):
        assert classify(log(lines[:i]+lines[i+1:]))["status"]!="GUEST_CORE_PASS"
    assert classify(log(lines).replace("io_seeks=2","io_seeks=0"))["status"]=="GUEST_ORACLE_MISMATCH"
    assert classify(log(lines).replace("before=3 after=8","before=4 after=8"))["status"]=="GUEST_ORACLE_MISMATCH"
    assert classify(log(lines).replace(ORACLE[0],"0/0/0"))["status"]=="GUEST_ORACLE_MISMATCH"
    assert classify("\n".join(lines)+"\n"+EXIT)["status"]=="NO_GUEST_TERMINAL"
    print("KODI_WIIU_MP4_CLASSIFIER_HOST_TEST_PASS (solo classificatore)")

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
    with tempfile.TemporaryDirectory(prefix="cemu-mp4-") as temp:
        for mode in modes:
            result=gate.attempt(mode,cemu,rpx,a.output,120,Path(temp),
                                icds[0] if len(icds)==1 else None)
            results.append(result)
            # Fallback renderer consentito solo prima dell'esecuzione guest.
            if result["status"]=="GUEST_CORE_PASS" or result["markers"] or result["guest_exit"]:
                break
    outcome={"release":"v2.6","cemu_sha256":gate.CEMU_SHA,
             "rpx_sha256":a.rpx_sha,"source":a.source,"attempts":results,
             "mp4_pass":any(r["status"]=="GUEST_CORE_PASS" for r in results)}
    (a.output/"summary.json").write_text(json.dumps(outcome,indent=2))
    print(json.dumps(outcome,indent=2))
    raise SystemExit(0 if outcome["mp4_pass"] else 1)

if __name__=="__main__":
    main()
