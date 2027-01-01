#!/usr/bin/env python3
"""Cemu experimental: preserve actual CPU staging copies of aligned base RGBA8 surfaces."""
import argparse,hashlib,subprocess
from pathlib import Path
COMMIT="a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98"
PATH="src/Cafe/OS/libs/gx2/GX2_Surface_Copy.cpp"
ORIGINAL_BLOB="fe785d612c32c5a4b02bdc28a5cdc9f2e3d09e55"
PATCHED_BLOB="41ed638fe4655f15952f5fcd3acce8f6421e0e57"
OLD="\tif (srcSurface->tileMode == Latte::E_GX2TILEMODE::TM_2D_TILED_THIN1 && dstSurface->tileMode == Latte::E_GX2TILEMODE::TM_LINEAR_SPECIAL )".encode()
NEW="\t// Una destinazione LINEAR_SPECIAL richiede una copia CPU reale; il\n\t// vecchio filtro per framebuffer di giochi non deve sopprimerla.\n\tconst bool linearColorReadback =\n\t\tsrcSurface->tileMode == Latte::E_GX2TILEMODE::TM_LINEAR_ALIGNED &&\n\t\tdstSurface->tileMode == Latte::E_GX2TILEMODE::TM_LINEAR_SPECIAL &&\n\t\tsrcSurface->dim == Latte::E_DIM::DIM_2D && dstSurface->dim == Latte::E_DIM::DIM_2D &&\n\t\tsrcSurface->aa == 0 && dstSurface->aa == 0 &&\n\t\tsrcSurface->depth == 1 && dstSurface->depth == 1 &&\n\t\tsrcMip == 0 && dstMip == 0 && srcSlice == 0 && dstSlice == 0 &&\n\t\tsrcSurface->width == dstSurface->width && srcSurface->height == dstSurface->height &&\n\t\tsrcSurface->width == 854 && srcSurface->height == 480 &&\n\t\tsrcFormat == Latte::E_GX2SURFFMT::R8_G8_B8_A8_UNORM && dstFormat == srcFormat &&\n\t\t(uint32)srcSurface->imagePtr != 0 && (uint32)dstSurface->imagePtr != 0 &&\n\t\t(uint32)srcSurface->imagePtr != (uint32)dstSurface->imagePtr &&\n\t\tsrcSurface->pitch >= srcSurface->width && dstSurface->pitch >= dstSurface->width &&\n\t\t(srcSurface->resFlag == 0 || srcSurface->resFlag == 3) && dstSurface->resFlag == 0;\n\tif (srcSurface->width == 854 && srcSurface->height == 480 && srcFormat == Latte::E_GX2SURFFMT::R8_G8_B8_A8_UNORM)\n\t\tcemuLog_log(LogType::Force, \"CEMU_LINEAR_STAGING_GUARD match={} src_flags={} dst_flags={} src_pitch={} dst_pitch={} src_tile={} dst_tile={}\",\n\t\t\tlinearColorReadback ? 1 : 0, (uint32)srcSurface->resFlag, (uint32)dstSurface->resFlag,\n\t\t\t(uint32)srcSurface->pitch, (uint32)dstSurface->pitch, (uint32)srcSurface->tileMode.value(), (uint32)dstSurface->tileMode.value());\n\n\tif ((srcSurface->tileMode == Latte::E_GX2TILEMODE::TM_2D_TILED_THIN1 && dstSurface->tileMode == Latte::E_GX2TILEMODE::TM_LINEAR_SPECIAL) || linearColorReadback)".encode()
OLD2="\tgx2SurfaceCopySoftware(inputData, surfOutSrc.height, srcPitch, srcDepth, srcSlice, srcSwizzle, srcHwTileMode,\n\t\toutputData, surfOutDst.height, dstPitch, dstDepth, dstSlice, dstSwizzle, dstHwTileMode,\n\t\tcopyWidth, copyHeight, dstBpp);".encode()
NEW2="\tgx2SurfaceCopySoftware(inputData, surfOutSrc.height, srcPitch, srcDepth, srcSlice, srcSwizzle, srcHwTileMode,\n\t\toutputData, surfOutDst.height, dstPitch, dstDepth, dstSlice, dstSwizzle, dstHwTileMode,\n\t\tcopyWidth, copyHeight, dstBpp);\n\tif (linearColorReadback)\n\t\tcemuLog_log(LogType::Force, \"CEMU_LINEAR_STAGING_COPY width={} height={} src_flags={} dst_flags={} src_pitch={} dst_pitch={} src_tile={} dst_tile={}\",\n\t\t\tcopyWidth, copyHeight, (uint32)srcSurface->resFlag, (uint32)dstSurface->resFlag,\n\t\t\tsrcPitch, dstPitch, srcHwTileMode, dstHwTileMode);".encode()
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def patch(raw):
    if blob(raw)!=ORIGINAL_BLOB or raw.count(OLD)!=1 or raw.count(OLD2)!=1:
        raise ValueError("Sorgente GX2CopySurface non corrispondente")
    result=raw.replace(OLD,NEW,1).replace(OLD2,NEW2,1)
    if blob(result)!=PATCHED_BLOB or result.count(NEW)!=1 or result.count(NEW2)!=1 or result.replace(NEW2,OLD2,1).replace(NEW,OLD,1)!=raw:
        raise ValueError("Patch non corrispondente o modifica non reversibile")
    return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path);p.add_argument("--check",action="store_true")
    a=p.parse_args();root=a.source.resolve()
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=COMMIT:raise ValueError("Pin Cemu inatteso")
    path=root/PATH; result=patch(path.read_bytes())
    if not a.check:path.write_bytes(result)
    print("CEMU_LINEAR_STAGING_VIEWS_PATCH_"+("CHECKED" if a.check else "APPLIED"),ORIGINAL_BLOB,PATCHED_BLOB)
if __name__=="__main__":main()
