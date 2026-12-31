#!/usr/bin/env python3
"""Verifica ABI e word nel segmento disassemblato della funzione reale."""
from pathlib import Path
import re
import sys

def verify(root):
    for name in ("control", "tw", "twi", "tw_taken", "twi_taken"):
        data = (root / f"{name}.rpx").read_bytes()
        if data[:6] != b"\x7fELF\x01\x02" or data[16:20] != b"\xfe\x01\x00\x14":
            raise ValueError(f"{name}: RPX ELF32BE PPC FE01 non valido")
        disasm = (root / f"{name}-disasm.txt").read_text()
        if name == "control":
            # Nessuna funzione probe nel controllo; non escludere istruzioni
            # di libreria non correlate che non sono eseguite dal test.
            assert not re.search(r"<execute_tw(?:i)?(?:\.[^>]*)?>:", disasm)
            continue
        kind = "twi" if name.startswith("twi") else "tw"
        body = re.search(rf"^[0-9a-f]+ <execute_{kind}(?:\.[^>]*)?>:\n(.*?)(?:\n\s*\n|\Z)",
                         disasm, re.M | re.S)
        if body is None:
            raise ValueError(f"{name}: funzione probe non trovata")
        word = "7c 8a 48 08" if kind == "tw" else "0c 89 00 00"
        if len(re.findall(rf"^\s*[0-9a-f]+:\s+{word}\s+",body[1],re.M | re.I)) != 1:
            raise ValueError(f"{name}: word {word} assente o ambigua")
        print(f"{name}: parola PPC verificata {word}")
if __name__ == "__main__":
    verify(Path(sys.argv[1]))
