#!/usr/bin/env python3
"""Cemu experimental: preserve actual CPU staging copies of aligned base RGBA8 surfaces."""
import argparse,hashlib,subprocess
from pathlib import Path
COMMIT="a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98"
PATH="src/Cafe/OS/libs/gx2/GX2_Surface_Copy.cpp"
ORIGINAL_BLOB="fe785d612c32c5a4b02bdc28a5cdc9f2e3d09e55"
PATCHED_BLOB="90c130bd9aacfcf6aef69b3a2214e9ebb7b22d2d"
OLD="\tif (srcSurface->tileMode == Latte::E_GX2TILEMODE::TM_2D_TILED_THIN1 && dstSurface->tileMode == Latte::E_GX2TILEMODE::TM_LINEAR_SPECIAL )".encode()
NEW="\t// Una destinazione LINEAR_SPECIAL richiede una copia CPU reale; il\n\t// vecchio filtro per framebuffer di giochi non deve sopprimerla.\n\tconst bool linearColorReadback =\n\t\tsrcSurface->tileMode == Latte::E_GX2TILEMODE::TM_LINEAR_ALIGNED &&\n\t\tdstSurface->tileMode == Latte::E_GX2TILEMODE::TM_LINEAR_SPECIAL &&\n\t\tsrcSurface->dim == Latte::E_DIM::DIM_2D && dstSurface->dim == Latte::E_DIM::DIM_2D &&\n\t\tsrcSurface->aa == 0 && dstSurface->aa == 0 &&\n\t\tsrcSurface->depth == 1 && dstSurface->depth == 1 &&\n\t\tsrcMip == 0 && dstMip == 0 && srcSlice == 0 && dstSlice == 0 &&\n\t\tsrcSurface->width == dstSurface->width && srcSurface->height == dstSurface->height &&\n\t\tsrcSurface->width == 854 && srcSurface->height == 480 &&\n\t\tsrcFormat == Latte::E_GX2SURFFMT::R8_G8_B8_A8_UNORM && dstFormat == srcFormat &&\n\t\t(uint32)srcSurface->imagePtr != 0 && (uint32)dstSurface->imagePtr != 0 &&\n\t\t(uint32)srcSurface->imagePtr != (uint32)dstSurface->imagePtr &&\n\t\tsrcSurface->pitch >= srcSurface->width && dstSurface->pitch >= dstSurface->width &&\n\t\t(srcSurface->resFlag & GX2_RESFLAG_USAGE_COLOR_BUFFER) != 0 && dstSurface->resFlag == 0;\n\n\tif ((srcSurface->tileMode == Latte::E_GX2TILEMODE::TM_2D_TILED_THIN1 && dstSurface->tileMode == Latte::E_GX2TILEMODE::TM_LINEAR_SPECIAL) || linearColorReadback)".encode()
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def patch(raw):
    if blob(raw)!=ORIGINAL_BLOB or raw.count(OLD)!=1:
        raise ValueError("Sorgente GX2CopySurface non corrispondente")
    result=raw.replace(OLD,NEW,1)
    if blob(result)!=PATCHED_BLOB or result.count(NEW)!=1 or result.replace(NEW,OLD,1)!=raw:
        raise ValueError("Patch non corrispondente o modifica non reversibile")
    return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path);p.add_argument("--check",action="store_true")
    a=p.parse_args();root=a.source.resolve()
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=COMMIT:raise ValueError("Pin Cemu inatteso")
    path=root/PATH; result=patch(path.read_bytes())
    if not a.check:path.write_bytes(result)
    print("CEMU_LINEAR_STAGING_PATCH_"+("CHECKED" if a.check else "APPLIED"),ORIGINAL_BLOB,PATCHED_BLOB)
if __name__=="__main__":main()
