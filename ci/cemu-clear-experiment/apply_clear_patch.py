#!/usr/bin/env python3
"""Patch minima sperimentale Cemu 2.6: mirror RAM del clear lineare senza draw."""
import argparse
import hashlib
from pathlib import Path
import subprocess

COMMIT="a6fb0a48eb437a8a41c13b782ac8ae0433bf8f98"
PATH="src/Cafe/HW/Latte/Core/LatteRenderTarget.cpp"
ORIGINAL_BLOB="2efef5bfffcd7e10d886cb8919a697a37ef9cde7"
PATCHED_BLOB="fb20b48ff20ce01c7015d7609fc9a36dbefc291d"
ANCHORS=(
    ("void LatteRenderTarget_applyTextureColorClear(LatteTexture* texture, uint32 sliceIndex, uint32 mipIndex, float r, float g, float b, float a, uint64 eventCounter)".encode(),"// La GPU puo' mantenere piu' alias per lo stesso indirizzo fisico.\n// Solo la vista esatta usata anche dal draw deve aggiornare la RAM:\n// effettuare il mirroring dopo avere cancellato tutti gli alias.\nstatic void LatteRenderTarget_scheduleColorClearReadback(MPTR physAddr, Latte::E_GX2SURFFMT format,\n\tLatte::E_HWTILEMODE tileMode, uint32 width, uint32 height, uint32 pitch,\n\tuint32 sliceIndex, uint32 mipIndex, uint32 viewNumSlices, uint64 eventCounter)\n{\n\tif (tileMode != Latte::E_HWTILEMODE::TM_LINEAR_ALIGNED || sliceIndex != 0 ||\n\t\tmipIndex != 0 || viewNumSlices != 1)\n\t\treturn;\n\n\tLatteTextureView* view = LatteTextureViewLookupCache::lookupSliceEx(physAddr, width, height,\n\t\tpitch, mipIndex, sliceIndex, format, false);\n\tif (!view || !view->baseTexture)\n\t\treturn;\n\n\tLatteTexture* texture = view->baseTexture;\n\t// Il readback corrente copia esclusivamente il layer/mip base;\n\t// nessuna estensione a viste di formato, dimensione o indirizzo diversi.\n\tif (texture->isDepth || !texture->enableReadback || texture->tileMode != tileMode ||\n\t\ttexture->dim != Latte::E_DIM::DIM_2D || texture->depth != 1 ||\n\t\ttexture->overwriteInfo.hasResolutionOverwrite || texture->physAddress != physAddr ||\n\t\ttexture->width != width || texture->height != height || texture->pitch != pitch ||\n\t\ttexture->format != format || view->format != format ||\n\t\tview->firstSlice != 0 || view->firstMip != 0)\n\t\treturn;\n\n\tLatteTexture_TrackTextureGPUWrite(texture, sliceIndex, mipIndex, eventCounter);\n\tLatteTextureReadback_Initate(view);\n}\n\nvoid LatteRenderTarget_applyTextureColorClear(LatteTexture* texture, uint32 sliceIndex, uint32 mipIndex, float r, float g, float b, float a, uint64 eventCounter)".encode()),
    ("\t\t\tLatteRenderTarget_applyTextureColorClear(newColorView->baseTexture, colorBufferViewFirstSlice, colorBufferMipIndex, r, g, b, a, eventCounter);\n\t\t}\n\t}\n\t// clear depth or stencil buffer (if flag set)".encode(),"\t\t\tLatteRenderTarget_applyTextureColorClear(newColorView->baseTexture, colorBufferViewFirstSlice, colorBufferMipIndex, r, g, b, a, eventCounter);\n\t\t}\n\t\tLatteRenderTarget_scheduleColorClearReadback(colorBufferMPTR, colorBufferFormat, colorBufferTilemode,\n\t\t\tcolorBufferWidth, colorBufferHeight, colorBufferPitch, colorBufferViewFirstSlice,\n\t\t\tcolorBufferMipIndex, colorBufferViewNumSlice, eventCounter);\n\t}\n\t// clear depth or stencil buffer (if flag set)".encode()),
)

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def patch(raw):
    if blob(raw)!=ORIGINAL_BLOB:
        raise ValueError("Sorgente Cemu clear non corrispondente al pin")
    result=raw
    for old,new in ANCHORS:
        if result.count(old)!=1:raise ValueError("Ancora sorgente inattesa")
        result=result.replace(old,new,1)
    reversed_result=result
    for old,new in reversed(ANCHORS):
        if reversed_result.count(new)!=1:raise ValueError("Ancora patch inattesa")
        reversed_result=reversed_result.replace(new,old,1)
    if blob(result)!=PATCHED_BLOB or reversed_result!=raw:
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
