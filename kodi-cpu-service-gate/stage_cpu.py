#!/usr/bin/env python3
"""Servizio CPU Kodi originale; soltanto include del clock instradato al CLog verificato."""
from pathlib import Path
import argparse
import hashlib
import subprocess
import importlib.util
ROOT=Path(__file__).resolve().parents[1]
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
    "xbmc/utils/CPUInfo.h":"b8c2c181fd69730ed1d46841dd92b74f82d5a747",
    "xbmc/utils/CPUInfo.cpp":"9f43c1025ab81e13205017be6c6db36ec993dbc3",
    "xbmc/threads/SystemClock.h":"92c490134a96a7a72e3e16883e968623ffc31c2d",
    "xbmc/utils/Temperature.h":"9d2a019aa1d6edbca3a8559b1674951dd74083eb",
    "xbmc/utils/IArchivable.h":"c481e7b6a0d08d219a2754a4574ab4cd0427195d",
    "xbmc/ServiceBroker.cpp":"fbcadb605322bd0ff9d5595706e3012f56a55022",
    "xbmc/ServiceBroker.h":"659b07d61d8866f79e543e3141ff01c8a569468c",
}
PRIOR={
    "kodi-clog-gate/stage_clog.py":"ee0c376defd8b6b61d65d48b0405b5a6ca82cb27",
    "kodi-clog-gate/source/wiiu_platform_log_chunked.cpp":"66f52afd5ace6dfddd78206309e19d83af2d82e8",
}
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
def stage(data, prior):
    clock=data["xbmc/threads/SystemClock.h"]
    needle=b'#include "utils/log.h"\n'
    if clock.count(needle)!=1:raise ValueError("Include clock non corrispondente")
    clock=clock.replace(needle,b'#include "kodi_clog_original.h"\n')
    ls=data["xbmc/ServiceBroker.cpp"].splitlines(keepends=True)
    part=ls[353:367]
    if len(part)!=14 or part[0].strip()!=b"std::shared_ptr<CCPUInfo> CServiceBroker::GetCPUInfo()" or part[-1].strip()!=b"}":
        raise ValueError("Range broker CPU non corrispondente")
    raw=b"".join(part)
    if prior.count(b"CLog& CServiceBroker::GetLogging()")!=1:raise ValueError("Stage CLog non corrispondente")
    return clock,prior+b'\n#include "utils/CPUInfo.h"\n'+raw+b"\n",raw
def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("stage",type=Path)
    a=p.parse_args();src=a.source.resolve();out=a.stage.resolve()
    rev=subprocess.check_output(["git","-c","safe.directory="+str(src),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=PIN:raise ValueError("Kodi source non corrispondente")
    data={}
    for path,sha in BLOBS.items():
        raw=(src/path).read_bytes()
        if blob(raw)!=sha:raise ValueError("Blob non corrispondente "+path)
        data[path]=raw
    for path,sha in PRIOR.items():
        if blob((ROOT/path).read_bytes())!=sha:raise ValueError("Blob precedente non corrispondente "+path)
    methods=out/"kodi_clog_original.cpp"
    spec=importlib.util.spec_from_file_location("clog_stage",ROOT/"kodi-clog-gate/stage_clog.py")
    clog=importlib.util.module_from_spec(spec);spec.loader.exec_module(clog)
    old_header,old_body,_=clog.stage(clog.verified(src,clog.BLOBS))
    if methods.read_bytes()!=old_body or (out/"kodi_clog_original.h").read_bytes()!=old_header:
        raise ValueError("Stage CLog precedente non identico")
    clock,body,raw=stage(data,old_body)
    (out/"threads").mkdir(exist_ok=True)
    (out/"threads/SystemClock.h").write_bytes(clock)
    methods.write_bytes(body)
    lines=["source="+PIN]+[f"blob {h} {k}" for k,h in BLOBS.items()]+[f"prior {h} {k}" for k,h in PRIOR.items()]
    lines += ["exact ServiceBroker.cpp lines354-367 sha256="+hashlib.sha256(raw).hexdigest(),
              "adapted SystemClock.h include only sha256="+hashlib.sha256(clock).hexdigest(),
              "stage broker sha256="+hashlib.sha256(body).hexdigest(),
              "Full original CCPUInfo and ServiceBroker declaration and accessors; Wii U native core/clock adapter. No usage/temp measurements or SIMD feature claims."]
    (out/"cpu-service-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_CPU_SERVICE_SOURCE_STAGE_PASS")
if __name__=="__main__":
    main()
