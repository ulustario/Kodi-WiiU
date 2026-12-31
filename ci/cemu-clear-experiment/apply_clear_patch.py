#!/usr/bin/env python3
"""Patch minima sperimentale Cemu 2.6: mirror RAM del clear lineare senza draw."""
import argparse
import hashlib
from pathlib import Path
import subprocess

COMMIT="a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98"
PATH="src/Cafe/HW/Latte/Core/LatteRenderTarget.cpp"
ORIGINAL_BLOB="2efef5bfffcd7e10d886cb8919a697a37ef9cde7"
PATCHED_BLOB="acbfdcdf871df90ebfe5d544af02122a017d3d84"
OLD="\t\tg_renderer->texture_clearColorSlice(texture, sliceIndex, mipIndex, r, g, b, a);\n\t\tLatteTexture_MarkDynamicTextureAsChanged(texture->baseView, sliceIndex, mipIndex, eventCounter);".encode()
NEW="\t\tg_renderer->texture_clearColorSlice(texture, sliceIndex, mipIndex, r, g, b, a);\n\t\t// Come una draw, il clear modifica la texture GPU. Il percorso di\n\t\t// readback corrente copia soltanto il layer/mip base delle texture\n\t\t// 2D; non estendere il mirroring a risorse ancora non supportate.\n\t\tif (texture->enableReadback && texture->tileMode == Latte::E_HWTILEMODE::TM_LINEAR_ALIGNED &&\n\t\t\ttexture->dim == Latte::E_DIM::DIM_2D && texture->depth == 1 &&\n\t\t\t!texture->overwriteInfo.hasResolutionOverwrite &&\n\t\t\tsliceIndex == 0 && mipIndex == 0 &&\n\t\t\ttexture->baseView->baseTexture == texture && texture->baseView->format == texture->format &&\n\t\t\ttexture->baseView->firstSlice == 0 && texture->baseView->firstMip == 0)\n\t\t{\n\t\t\tLatteTexture_TrackTextureGPUWrite(texture, sliceIndex, mipIndex, eventCounter);\n\t\t\tLatteTextureReadback_Initate(texture->baseView);\n\t\t}\n\t\telse\n\t\t{\n\t\t\tLatteTexture_MarkDynamicTextureAsChanged(texture->baseView, sliceIndex, mipIndex, eventCounter);\n\t\t}".encode()

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def patch(raw):
    if blob(raw)!=ORIGINAL_BLOB or raw.count(OLD)!=1:
        raise ValueError("Sorgente Cemu clear non corrispondente al pin")
    result=raw.replace(OLD,NEW,1)
    if blob(result)!=PATCHED_BLOB or result.replace(NEW,OLD,1)!=raw:
        raise ValueError("Correzione clear non corrispondente al blob atteso")
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    root=args.source.resolve()
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=COMMIT:
        raise ValueError("Pin Cemu inatteso")
    path=root/PATH
    raw=path.read_bytes()
    staged=patch(raw)
    if not args.check:path.write_bytes(staged)
    print("CEMU_LINEAR_CLEAR_PATCH_"+("CHECKED" if args.check else "APPLIED"),ORIGINAL_BLOB,PATCHED_BLOB)
if __name__=="__main__":main()
