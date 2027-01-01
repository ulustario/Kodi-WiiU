#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Original diagnostic-only outlines, not copied from an existing typeface."""
import argparse,hashlib,io
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
# Original simple geometric dot patterns; only the required controlled names.
PATTERNS={
 ".notdef":("11111","10001","10101","10101","10101","10001","11111"),
 "space":("00000",)*7,
 "period":("00000","00000","00000","00000","00000","00100","00100"),
 "four":("00100","01100","10100","10100","11111","00100","00100"),
 "a":("00000","01110","00001","01111","10001","10001","01111"),
 "d":("00001","00001","01111","10001","10001","10001","01111"),
 "e":("00000","01110","10001","11111","10000","10001","01110"),
 "f":("00110","01001","01000","11110","01000","01000","01000"),
 "l":("01100","00100","00100","00100","00100","00100","01110"),
 "m":("00000","11010","10101","10101","10101","10101","10101"),
 "o":("00000","01110","10001","10001","10001","10001","01110"),
 "p":("00000","11110","10001","10001","11110","10000","10000"),
 "r":("00000","10110","11001","10000","10000","10000","10000"),
 "s":("00000","01111","10000","01110","00001","00001","11110"),
}
MAPPING={32:"space",46:"period",52:"four",**{ord(k):k for k in PATTERNS if len(k)==1}}
def make():
 fb=FontBuilder(1000,isTTF=True);order=list(PATTERNS)
 fb.setupGlyphOrder(order);fb.setupCharacterMap(MAPPING)
 glyphs={};metrics={}
 for name,rows in PATTERNS.items():
  pen=TTGlyphPen(None);xs=[]
  for row,pattern in enumerate(rows):
   for col,bit in enumerate(pattern):
    if bit!="1":continue
    x=50+100*col;y=100*(6-row);xs.append(x)
    pen.moveTo((x,y));pen.lineTo((x,y+90));pen.lineTo((x+90,y+90));pen.lineTo((x+90,y));pen.closePath()
  glyphs[name]=pen.glyph();metrics[name]=(600,min(xs) if xs else 0)
 fb.setupGlyf(glyphs);fb.setupHorizontalMetrics(metrics)
 fb.setupHorizontalHeader(ascent=800,descent=-200)
 fb.setupNameTable({"familyName":"SD Diagnostic Outline","styleName":"Regular","uniqueFontIdentifier":"SD-Diagnostic-Outline-1","fullName":"SD Diagnostic Outline Regular","psName":"SDDiagnosticOutline-Regular","version":"Version 1.0","licenseDescription":"CC0 1.0 Universal","licenseInfoURL":"https://creativecommons.org/publicdomain/zero/1.0/"})
 fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200)
 fb.setupPost();fb.setupMaxp()
 fb.font.recalcTimestamp=False;fb.font["head"].created=2082844800;fb.font["head"].modified=2082844800
 out=io.BytesIO();fb.font.save(out);return out.getvalue()
def main():
 p=argparse.ArgumentParser();p.add_argument("out",type=Path);a=p.parse_args()
 raw=make();assert raw==make()
 a.out.write_bytes(raw);print("KODI_FONT_FIXTURE",len(raw),hashlib.sha256(raw).hexdigest())
if __name__=="__main__":main()
