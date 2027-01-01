#!/usr/bin/env python3
"""Compare compiler-emitted ABI offsets to independent pointer-slot layout."""
import pathlib
import struct
import sys
raw = pathlib.Path(sys.argv[1]).read_bytes()
width = int(sys.argv[2])
endian = sys.argv[3]
assert width in (4,8) and endian in ("<",">")
expected = [0x56465332,width,27*width,*range(0,27*width,width),
            3*width,0,width,2*width,
            4*width,0,width,2*width,3*width]
assert len(raw)==4*len(expected)
actual = list(struct.unpack(endian + "I"*len(expected), raw))
assert actual==expected,(actual,expected)
print(f"KODI_VFS_ADDON_ABI_LAYOUT_PASS pointers={width} callbacks=26 table_bytes={27*width} instance_bytes={3*width} exports=compile_only")
