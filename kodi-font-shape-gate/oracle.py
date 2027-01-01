#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Strict ordered structural oracle; actual raster reference frozen after host proof."""
import argparse,re
from pathlib import Path
NAMES=("malformed.mp4","sample.mp4")
GLYPHS={c:i for i,c in enumerate(" .4adeflmoprs",1)}
def classify(text):
 rows=text.splitlines()
 if len(rows)!=40 or rows[:2]!=["KODI_FONT_LIBS ft=2.13.2 hb=8.3.0 units=1000 glyphs=14","KODI_FONT_NEGATIVE empty_shape=1 missing_glyph=1"]:return False
 at=2
 for j,name in enumerate(NAMES):
  total=0
  for i,c in enumerate(name):
   m=re.fullmatch(fr"KODI_FONT_SHAPE name={j} index={i} glyph={GLYPHS[c]} cluster={i} advance=(\d+) styled=1",rows[at]);at+=1
   if not m or not 1<=int(m[1])<=4096:return False
   total+=int(m[1])
  if rows[at]!=f"KODI_FONT_NAME name={j} glyphs={len(name)} advance={total} original=1":return False
  at+=1
 for id in range(2,14):
  m=re.fullmatch(fr"KODI_FONT_RASTER glyph={id} width=(\d+) rows=(\d+) pitch=(\d+) left=(-?\d+) top=(-?\d+) advance=(\d+) coverage=(\d+) crc=([0-9a-f]{{8}}) repeat=1",rows[at]);at+=1
  if not m:return False
  w,h,p,left,top,adv,cov=map(int,m.groups()[:7])
  if not(1<=w<=16 and 1<=h<=24 and p==w and -16<=left<=16 and -24<=top<=24 and 1<=adv<=4096 and 1<=cov<=w*h*255):return False
 return rows[at:]==["KODI_FONT_PASS names=2 glyphs=23 raster=12 actual_ft_hb=1 original_shape=1"]
def model():
 rows=["KODI_FONT_LIBS ft=2.13.2 hb=8.3.0 units=1000 glyphs=14","KODI_FONT_NEGATIVE empty_shape=1 missing_glyph=1"]
 for j,name in enumerate(NAMES):
  for i,c in enumerate(name):rows.append(f"KODI_FONT_SHAPE name={j} index={i} glyph={GLYPHS[c]} cluster={i} advance=900 styled=1")
  rows.append(f"KODI_FONT_NAME name={j} glyphs={len(name)} advance={len(name)*900} original=1")
 for id in range(2,14):rows.append(f"KODI_FONT_RASTER glyph={id} width=10 rows=12 pitch=10 left=0 top=12 advance=900 coverage=1020 crc=12345678 repeat=1")
 rows.append("KODI_FONT_PASS names=2 glyphs=23 raster=12 actual_ft_hb=1 original_shape=1");return rows
def selftest():
 rows=model();assert classify("\n".join(rows))
 for i in range(len(rows)):assert not classify("\n".join(rows[:i]+rows[i+1:]))
 for old,new in (("glyph=9","glyph=8"),("pitch=10","pitch=9"),("coverage=1020","coverage=0"),("styled=1","styled=0")):
  assert not classify("\n".join(rows).replace(old,new,1))
 print(f"KODI_FONT_ORACLE_UNIT_PASS rows={len(rows)} negatives={len(rows)+4}")
def main():
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("log",type=Path,nargs="?");a=p.parse_args()
 if a.self_test:selftest();return 0
 if a.log is None:p.error("log richiesto")
 return 0 if classify(a.log.read_text()) else 1
if __name__=="__main__":raise SystemExit(main())
