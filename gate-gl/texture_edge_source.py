#!/usr/bin/env python3
"""Prova il corpo originale ClampToEdge e la correzione riga per riga."""
from pathlib import Path
import hashlib,sys
TEXTURE_BLOB="cfc506d48c2ec003e7f8936e48870de71664fbc0"
FORMATS_BLOB="2aab71a947d12cebc6808b73bc9871519bec3512"
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
OLD=b"""    unsigned char *src = m_pixels + imagePitch - blockSize;
    unsigned char *dst = m_pixels;
    for (unsigned int y = 0; y < imageRows; y++)
    {
"""
NEW=b"""    unsigned char *dst = m_pixels;
    for (unsigned int y = 0; y < imageRows; y++)
    {
      const unsigned char *src = dst + imagePitch - blockSize;
"""
def fix_clamp(raw):
    if raw.count(OLD)!=1:raise ValueError("Ancora ClampToEdge inattesa")
    return raw.replace(OLD,NEW,1)
def main(kodi,out):
    raw=(kodi/"xbmc/guilib/Texture.cpp").read_bytes()
    formats=(kodi/"xbmc/guilib/TextureFormats.h").read_bytes()
    if blob(raw)!=TEXTURE_BLOB or blob(formats)!=FORMATS_BLOB:raise ValueError("Blob texture inattesi")
    a,b=b"void CTexture::ClampToEdge()",b"std::unique_ptr<CTexture> CTexture::LoadFromFile("
    c,d=b"unsigned int CTexture::GetPitch(unsigned int width) const",b"bool CTexture::HasAlpha() const"
    for marker in (a,b,c,d):
        if raw.count(marker)!=1:raise ValueError("Confine corpo texture inatteso")
    original=raw[raw.index(a):raw.index(b)]
    getters=raw[raw.index(c):raw.index(d)]
    fixed=fix_clamp(original)
    (out/"guilib").mkdir(parents=True,exist_ok=True)
    (out/"guilib/TextureFormats.h").write_bytes(formats)
    notice=b"".join(raw.splitlines(keepends=True)[:8])
    include=b'#include "texture_edge_host.hpp"\n#include <cstring>\n'
    (out/"original.cpp").write_bytes(notice+include+original+getters)
    (out/"fixed.cpp").write_bytes(notice+include+fixed+getters)
    proof={
        "original_clamp_sha256":hashlib.sha256(original).hexdigest(),
        "fixed_clamp_sha256":hashlib.sha256(fixed).hexdigest(),
        "original_getters_sha256":hashlib.sha256(getters).hexdigest(),
    }
    (out/"source-proof.txt").write_text("\n".join(f"{key}={value}" for key,value in proof.items())+"\n")
    print("KODI_TEXTURE_EDGE_SOURCE_STAGE_PASS")
if __name__=="__main__":main(*(Path(x) for x in sys.argv[1:]))
