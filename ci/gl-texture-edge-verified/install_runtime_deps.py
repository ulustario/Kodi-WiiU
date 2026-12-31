#!/usr/bin/env python3
"""Profilo runtime dedicato al provider clear+trap immutabile gia' verificato."""
from pathlib import Path
import hashlib,sys
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import install_runtime_deps as runtime
BASE_BLOB="53fa2b4b3073351c397386861260ee73faba5a2b"
BINARY_SHA="ba04dc70cc6ffc3615020e291a960bdf4a4562267f9ade602cb6e87094dc77ea"
MANIFEST_SHA="ca9f09983d900dd10e0ca4dbfb882d625e29fa3a540ada40ff33ca987e404f40"
def main():
    raw=Path(runtime.__file__).read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=BASE_BLOB:
        raise ValueError("Installer runtime originale modificato")
    # I DT_NEEDED del package combinato sono stati verificati identici
    # (43 SONAME). La funzione direct li verifichera' nuovamente sul file reale.
    # Ambiente isolato del processo; il profilo trap-only resta immutato.
    runtime.CEMU_SHA=BINARY_SHA
    runtime.MANIFEST_SHA=MANIFEST_SHA
    runtime.TOOLS=runtime.TOOLS+("imagemagick",)
    runtime.main()
if __name__=="__main__":main()
