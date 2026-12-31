#!/usr/bin/env python3
"""Stage del core CLog originale e del vero ciclo di vita logging ServiceBroker."""
from pathlib import Path
import argparse
import hashlib
import subprocess
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
ROOT=Path(__file__).resolve().parents[1]
BLOBS={
    "xbmc/utils/log.h":"44626189bb34b703b229e4ca8a5c9f096c9f9c1c",
    "xbmc/utils/log.cpp":"24bd5072f6df54cff8841fc25260f6fdcaca8ad1",
    "xbmc/ServiceBroker.h":"659b07d61d8866f79e543e3141ff01c8a569468c",
    "xbmc/ServiceBroker.cpp":"fbcadb605322bd0ff9d5595706e3012f56a55022",
    "xbmc/utils/GlobalsHandling.h":"a51cc08d339e9004781ee87028d2ee8766175df8",
    "xbmc/utils/StringUtils.h":"65471f9725001d870797cfb0c56e9c3bc05d17da",
    "xbmc/utils/StringUtils.cpp":"2c77e58ebd70a151a6739fb5227a2bd8d72243cd",
    "xbmc/utils/TimeFormat.h":"595f532e6c8e18d0299204349ea8ed7262701878",
    "xbmc/utils/params_check_macros.h":"550e229e7c6d76f8a27f9b255fc7bd29947286e5",
    "xbmc/commons/ilog.h":"9fe074af4140b669e79b254fc0cd6731166ecda2",
    "xbmc/utils/logtypes.h":"f41aa7eb0751cd83103550d93c5086e82061ae92",
    "xbmc/utils/IPlatformLog.h":"6ccf98d33480f45fdd987eed248b2f8ec63c4cac",
}
PRIOR={
    "kodi-platform-log-gate/source/main.cpp":"8981c53ecf4ba348296c6c8d6cbdc6fadabf0452",
    "kodi-platform-log-gate/source/wiiu_platform_log.cpp":"69e5a8b2fb4cd8ded3cad5bb6fb33982223f675e",
    "kodi-platform-log-gate/build.sh":"3b3bcb3ca5beb114d1e0791d7a7f61c89577c7df",
    "kodi-platform-log-gate/patch_spdlog.py":"f1c06de34257f82a59104dc09903ca5c21bb0d9f",
}
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
def verified(root,blobs):
    d={}
    for path,sha in blobs.items():
        raw=(root/path).read_bytes()
        if blob(raw)!=sha:raise ValueError("Blob non corrispondente "+path)
        d[path]=raw
    return d

def stage(data):
    report=[]
    def exact(path,a,b,first,last):
        v=data[path].splitlines(keepends=True)[a-1:b]
        if len(v)!=b-a+1 or v[0].strip()!=first or v[-1].strip()!=last:
            raise ValueError(f"Range Kodi non corrispondente {path}:{a}-{b}")
        raw=b"".join(v)
        report.append(f"exact {path}:{a}-{b} sha256={hashlib.sha256(raw).hexdigest()}")
        return raw
    h="xbmc/utils/log.h";c="xbmc/utils/log.cpp";svc="xbmc/ServiceBroker.cpp"
    st="xbmc/utils/StringUtils.cpp"
    notice=b"".join(data[h].splitlines(keepends=True)[:8])
    hdr=notice+b"#pragma once\n"+exact(h,11,24,b"// spdlog specific defines",b"// clang-format on")+b'''
#include "commons/ilog.h"
#include "utils/IPlatformLog.h"
#include "utils/logtypes.h"
#include <spdlog/spdlog.h>
#include <spdlog/sinks/dist_sink.h>
#include <string>
#include <memory>
#include <mutex>

// Dichiarazione limitata del core originale, non ABI CLog completa.
// Nessuna implementazione fittizia delle virtual settings callbacks.
class CLog
{
public:
'''+exact(h,64,65,b"CLog();",b"~CLog();")+exact(h,77,81,b"void SetLogLevel(int level);",b"bool CanLogComponent(uint32_t component) const;")+exact(h,87,129,b"Logger GetLogger(const std::string& loggerName);",b'Log((level), (component), ("{}: " format), __FUNCTION__, ##__VA_ARGS__)')+b"\n"+exact(h,131,149,b"private:",b"Logger CreateLogger(const std::string& loggerName);")+b"\n"+exact(h,153,165,b"void FormatLineBreaks(std::string& message);",b"};")+b"\n"
    body=notice+b'''
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include "utils/StringUtils.h"

namespace {
'''+exact(c,34,34,b'static const std::string LogPattern = "%Y-%m-%d %T.%e T:%-5t %7l <%n>: %v";',b'static const std::string LogPattern = "%Y-%m-%d %T.%e T:%-5t %7l <%n>: %v";')+b"}\n\n"
    body+=exact(c,37,62,b"CLog::CLog()",b"}")+b"\n"
    body+=exact(c,160,197,b"void CLog::SetLogLevel(int level)",b"}")+b"\n"
    body+=exact(c,237,284,b"Logger CLog::GetLogger(const std::string& loggerName)",b"}")+b"\n"
    body+=exact(c,298,301,b"void CLog::FormatLineBreaks(std::string& message)",b"}")+b"\n"
    # Dichiarazione ServiceBroker e GlobalsHandling sono COMPLETE e originali.
    # Qui si compilano soltanto i corpi di ciclo di vita e accesso logging.
    body+=exact(svc,23,29,b"CServiceBroker::CServiceBroker()",b"}")+b"\n"
    body+=exact(svc,49,67,b"CLog& CServiceBroker::GetLogging()",b"}")+b"\n"
    body+=exact(st,664,680,b"int StringUtils::Replace(std::string &str, const std::string &oldStr, const std::string &newStr)",b"}")+b"\n"
    return hdr,body,report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("stage",type=Path)
    args=parser.parse_args()
    src=args.source.resolve()
    out=args.stage.resolve()
    rev=subprocess.check_output(["git","-c","safe.directory="+str(src),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=PIN:raise ValueError("Kodi source non corrispondente")
    data=verified(src,BLOBS)
    verified(ROOT,PRIOR)
    hdr,body,report=stage(data)
    out.mkdir(parents=True,exist_ok=True)
    (out/"kodi_clog_original.h").write_bytes(hdr)
    (out/"kodi_clog_original.cpp").write_bytes(body)
    lines=["source="+PIN]+[f"blob {sha} {p}" for p,sha in BLOBS.items()]
    lines += [f"prior {sha} {p}" for p,sha in PRIOR.items()]+report
    lines += ["stage header sha256="+hashlib.sha256(hdr).hexdigest(),
              "stage methods sha256="+hashlib.sha256(body).hexdigest(),
              "Full original ServiceBroker.h/GlobalsHandling.h, actual logging lifetime only; bounded CLog core, no settings ABI or mock methods."]
    (out/"clog-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_CLOG_SOURCE_STAGE_PASS")
if __name__=="__main__":
    main()
