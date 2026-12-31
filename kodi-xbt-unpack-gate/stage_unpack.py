#!/usr/bin/env python3
"""Seleziona la dichiarazione e il corpo originali di UnpackFrame, senza i servizi di skin."""
import hashlib
from pathlib import Path
import sys
BLOBS={"xbmc/guilib/TextureBundleXBT.h":"304605607fc9dceea9d7ac8da539474d88c15775",
       "xbmc/guilib/TextureBundleXBT.cpp":"f557d28a269684a76179ea9975f86a80326822c4"}
def select(data):
    h=data["xbmc/guilib/TextureBundleXBT.h"]
    c=data["xbmc/guilib/TextureBundleXBT.cpp"]
    notice=b"".join(h.splitlines(keepends=True)[:8])
    decl=b"  static std::vector<uint8_t> UnpackFrame(const CXBTFReader& reader, const CXBTFFrame& frame);\n"
    if h.count(decl)!=1:raise ValueError("Dichiarazione Kodi inattesa")
    marker=b"std::vector<uint8_t> CTextureBundleXBT::UnpackFrame("
    if c.count(marker)!=1:raise ValueError("Corpo Kodi inatteso")
    body=c[c.index(marker):]
    if not body.endswith(b"  return unpackedBuffer;\n}\n"):raise ValueError("Confine corpo inatteso")
    return (notice+b"""#pragma once
#include <cstdint>
#include <vector>
class CXBTFReader;
class CXBTFFrame;
// Proiezione dichiarativa del solo metodo statico, non ABI della classe completa.
class CTextureBundleXBT
{
public:
"""+decl+b"};\n",notice+b"""#include "guilib/TextureBundleXBT.h"
#include "guilib/XBTFReader.h"
#include "kodi_clog_original.h"
#include <lzo/lzo1x.h>
#include <lzo/lzoconf.h>
"""+body,body)
def main(src,stage,out):
    data={}
    for path,sha in BLOBS.items():
        raw=(src/path).read_bytes()
        if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=sha:
            raise ValueError("Blob originale inatteso "+path)
        data[path]=raw
    h,c,body=select(data)
    for name,value in (("TextureBundleXBT.h",h),("TextureBundleXBT.cpp",c)):
        (stage/"guilib"/name).write_bytes(value)
    lines=[f"blob {sha} {p}" for p,sha in BLOBS.items()]
    lines += ["exact UnpackFrame body sha256="+hashlib.sha256(body).hexdigest(),
              "stage decl sha256="+hashlib.sha256(h).hexdigest(),"stage source sha256="+hashlib.sha256(c).hexdigest()]
    (out/"unpack-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_XBT_UNPACK_SOURCE_STAGE_PASS")
if __name__=="__main__":main(*(Path(x) for x in sys.argv[1:]))
