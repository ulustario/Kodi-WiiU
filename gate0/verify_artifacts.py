#!/usr/bin/env python3
"""Verifica minima formato, non esecuzione: ELF32/PPC BE, Cafe RPX, WUHB."""
from pathlib import Path
import argparse
import hashlib
import struct

def header(path: Path, rpx: bool) -> None:
    data = path.read_bytes()
    if len(data) < 52 or data[:7] != b"\x7fELF\x01\x02\x01":
        raise ValueError(f"{path.name}: non ELF32 BE")
    etype, machine = struct.unpack_from(">HH", data, 16)
    if machine != 20:
        raise ValueError(f"{path.name}: non PowerPC")
    if rpx:
        # elf2rpl v1.3.5 fixFileHeader: 0xFE01; e_phoff=0, sezioni presenti.
        shoff = struct.unpack_from(">I", data, 32)[0]
        phoff = struct.unpack_from(">I", data, 28)[0]
        shentsize, shnum = struct.unpack_from(">HH", data, 46)
        if etype != 0xFE01 or phoff != 0 or shoff == 0 or shentsize != 40 or shnum == 0 or shoff + shentsize*shnum > len(data):
            raise ValueError(f"{path.name}: header Cafe RPX non valido")
    elif etype != 2:
        # ELF linkato può essere ET_DYN con PIE, non un oggetto relocabile.
        if etype != 3:
            raise ValueError(f"{path.name}: ELF non eseguibile")
    print(f"{path.name}: ELF32 BE PPC type=0x{etype:04x} bytes={len(data)}")

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("elf", type=Path)
    p.add_argument("rpx", type=Path)
    p.add_argument("wuhb", type=Path)
    a = p.parse_args()
    header(a.elf, False)
    header(a.rpx, True)
    data = a.wuhb.read_bytes()
    if len(data) < 32 or data[:4] != b"WUHB":
        raise ValueError("WUHB header non valido")
    for path in (a.elf, a.rpx, a.wuhb):
        print(f"{sha(path)}  {path.name}")
    print("KODI_WIIU_GATE0_FORMAT_PASS (build-only)")

if __name__ == "__main__":
    main()
