#!/usr/bin/env python3
"""Stage genuine original Kodi conversion matrix and pin previous decode/picture closure."""
import hashlib
from pathlib import Path
import subprocess
import sys
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
ROOT=Path(__file__).resolve().parents[1]
P="xbmc/cores/VideoPlayer/VideoRenderers/VideoShaders/"
BLOBS={
 P+"ConversionMatrix.cpp":"c7ed7471b098f4f57fc891dfba6cf149d4c0b1bc",
 P+"ConversionMatrix.h":"4f43fc0475eeaa9cba45e5322b1be5d8c0566238",
 P+"YUV2RGBShaderGL.cpp":"e9ff471f3dd3b43caddc815d2fb5928850e230c9",
 "system/shaders/GL/1.5/gl_yuv2rgb_basic.glsl":"7d5605c9cdf7eb879fe0586d848376f74e1e0b23",
 "system/shaders/GL/1.5/gl_yuv2rgb_vertex.glsl":"4772bd4172989ae062aea69ec37585a771555afb",
 "system/shaders/GL/1.5/gl_output.glsl":"98231026c391c8071988120974eb6d3a86b2d50e",
 "LICENSES/LGPL-2.1-or-later":"eb9066ccf9f1e451c44070a19e8614281ad9eb60"
}
PRIOR={
 "kodi-picture-gate/stage_picture.py":"66503878d9ae914f4406c2c873b7ed64bef602f7",
 "kodi-critical-gate/stage_critical.py":"91bf5c43d1562cf662297bad04af479a41c1e98c",
 "kodi-buffer-gate/stage_original.py":"f7b2af869c78c5c89ba81971e5984c01bfd46b68",
 "kodi-picture-gate/source/picture_bridge.c":"e3db0dcd32e733b3a5ca2e81f4b69312209e2662",
 "kodi-picture-gate/source/picture_bridge.h":"4bd9c3aa110bb2ea33534c3b57208e9132af06ab",
 "ffmpeg-gate/source/fixture_h264.h":"c9a25143b1955c481b070100f4cc01d519f94a41",
 "ffcodec-mp4-gate/source/fixture_mp4.h":"5ff04ce1c8c1fbb013fa9435de577fc2758a4089",
 "ffcodec-mp4-gate/source/main.c":"e006c10d4270bd9a2e69e81597cb3770c7a7ce8b"
}
def verified(root,paths):
    d={}
    for path,sha in paths.items():
        b=(root/path).read_bytes()
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()==sha,path
        d[path]=b
    return d
def main():
    source=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();proof=Path(sys.argv[3])
    assert subprocess.check_output(["git","-c","safe.directory="+str(source),"-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    data=verified(source,BLOBS);verified(ROOT,PRIOR)
    lines=["source="+PIN]+["original blob "+sha+" "+p for p,sha in BLOBS.items()]+["prior blob "+sha+" "+p for p,sha in PRIOR.items()]
    for path in (P+"ConversionMatrix.cpp",P+"ConversionMatrix.h"):
        raw=data[path]
        (out/Path(path).name).write_bytes(raw)
        lines.append("staged SHA256 "+hashlib.sha256(raw).hexdigest()+" "+Path(path).name)
    fallback=b"".join(data[P+"YUV2RGBShaderGL.cpp"].splitlines(keepends=True)[228:243])
    assert b"colSpace = AVCOL_SPC_BT470BG;" in fallback
    lines.append("original shader SetColParams range 229-243 SHA256="+hashlib.sha256(fallback).hexdigest())
    lines.append("Original full matrix compilation; GL shader blobs pinned for later rendering only, this gate does not render.")
    (out/"LICENSE.LGPL-2.1-or-later").write_bytes(data["LICENSES/LGPL-2.1-or-later"])
    proof.write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_LOCAL_PLAYBACK_SOURCE_STAGE_PASS")
if __name__=="__main__":main()
