#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Only diagnostic output/fixture entry adaptation; PPC32 OSReport %d, original probe body unchanged."""
import argparse,hashlib
from pathlib import Path
HOST_BLOB="f72e58c8a2dba02cd3cb392d810310685cb31c0b"
FONT="b2fec0e0bf5c2509d1a263ce654394478ef4cef8e0ab96ef501572a31f0d1b81"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("font",type=Path);p.add_argument("stage",type=Path);a=p.parse_args()
 raw=a.source.read_bytes();blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
 if blob!=HOST_BLOB:raise ValueError("Host probe source mismatch")
 font=a.font.read_bytes()
 if len(font)!=3488 or sha(font)!=FONT:raise ValueError("Font mismatch")
 source=raw.decode()
 start=source.index("int main(int argc,char** argv)")
 if source.count("std::printf(")!=6 or source.count('#include "original_font_shape.h"')!=1:raise ValueError("Output anchors mismatch")
 body=source[:start].replace('#include "original_font_shape.h"','#include "original_font_shape.h"\n#include <coreinit/debug.h>\n#include "font_fixture.h"').replace("std::printf(","OSReport(")
 if body.count("advance=%ld")!=1 or body.count("a.top,a.advance,a.sum")!=1:raise ValueError("PPC output anchors mismatch")
 body=body.replace("advance=%ld","advance=%d").replace("a.top,a.advance,a.sum","a.top,int(a.advance),a.sum")
 body+='int main(){\n static_assert(sizeof(void*)==4&&sizeof(long)==sizeof(int)&&__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big endian");\n return Run(kodi_font_fixture,sizeof(kodi_font_fixture))?0:1;\n}\n'
 header="#pragma once\n#include <cstdint>\ninline constexpr uint8_t kodi_font_fixture[]={\n"
 for i in range(0,len(font),16):header+=" "+",".join(str(x) for x in font[i:i+16])+",\n"
 header+="};\n"
 (a.stage/"native_probe.cpp").write_text(body);(a.stage/"font_fixture.h").write_text(header)
 (a.stage/"native-source-proof.txt").write_text(sha(raw)+"  host source\n"+sha(body.encode())+"  native probe (console format and entry only)\n"+FONT+"  font bytes\n"+sha(header.encode())+"  embedded font header\n")
if __name__=="__main__":main()
