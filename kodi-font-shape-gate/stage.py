#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Selected original methods; no full CGUIFontTTF/CGUITextLayout ABI."""
import argparse,hashlib,subprocess
from pathlib import Path
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
SPECS={"xbmc/guilib/GUIFont.h":"c14f8775ea2d1e9276d81c2818c1c09701dc91eb",
 "xbmc/guilib/GUIFontTTF.h":"2ed270343d4715e48583caf258dead47b5f7111b",
 "xbmc/guilib/GUIFontTTF.cpp":"e7bd08c7a9fafbc1474e040f7ae6f880cd567c58",
 "xbmc/guilib/GUITextLayout.cpp":"11c671b110efa935f7b87bfa9a8d1c2b43150a89"}
def extract(text,start,end):
 a=text.index(start);b=text.index(end,a);return text[a:b].rstrip()+"\n"
def main():
 p=argparse.ArgumentParser();p.add_argument("kodi",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
 def git(*args):return subprocess.check_output(["git","-c","safe.directory="+str(a.kodi.resolve()),"-C",str(a.kodi),*args])
 if git("rev-parse","HEAD").decode().strip()!=PIN:raise ValueError("Kodi pin mismatch")
 a.out.mkdir(parents=True,exist_ok=True);proof=[];source={}
 for path,blob in SPECS.items():
  raw=git("show",PIN+":"+path)
  if git("rev-parse","HEAD:"+path).decode().strip()!=blob or (a.kodi/path).read_bytes()!=raw:raise ValueError("Source mismatch "+path)
  proof.append(hashlib.sha256(raw).hexdigest()+"  "+path);source[path]=raw.decode()
 def section(path,start,end,name):
  body=extract(source[path],start,end);proof.append(hashlib.sha256(body.encode()).hexdigest()+"  "+name);return body
 typedefs=section("xbmc/guilib/GUIFont.h","typedef uint32_t character_t;","typedef std::vector<character_t> vecText;","character_t")+"typedef std::vector<character_t> vecText;\n"
 glyph=section("xbmc/guilib/GUIFontTTF.h","  struct Glyph\n","  struct Character\n","Glyph declaration")
 run=section("xbmc/guilib/GUIFontTTF.h","  struct RunInfo\n","  void AddReference();","RunInfo declaration")
 hb=section("xbmc/guilib/GUIFontTTF.cpp","std::vector<CGUIFontTTF::Glyph> CGUIFontTTF::GetHarfBuzzShapedGlyphs","CGUIFontTTF::Character* CGUIFontTTF::GetCharacter","GetHarfBuzzShapedGlyphs")
 utf=section("xbmc/guilib/GUITextLayout.cpp","void CGUITextLayout::AppendToUTF32(const std::wstring","void CGUITextLayout::AppendToUTF32(const std::string","AppendToUTF32(wide)")
 header='#pragma once\n#include <cstdint>\n#include <string>\n#include <vector>\n#include <harfbuzz/hb.h>\n'+typedefs+'\n// Bounded diagnostic declaration, NOT original full class ABI.\nclass CGUIFontTTF {\npublic:\n'+glyph+run+'  explicit CGUIFontTTF(hb_font_t* borrowed):m_hbFont(borrowed){}\n  std::vector<Glyph> GetHarfBuzzShapedGlyphs(const vecText& text);\nprivate:\n  hb_font_t* m_hbFont;\n};\nclass CGUITextLayout {\npublic:\n  static void AppendToUTF32(const std::wstring&,character_t,vecText&);\n};\n'
 (a.out/"original_font_shape.h").write_text(header)
 (a.out/"original_font_shape.cpp").write_text('#include "original_font_shape.h"\n'+hb+'\n'+utf)
 (a.out/"source-proof.txt").write_text("\n".join(proof)+"\n")
if __name__=="__main__":main()
