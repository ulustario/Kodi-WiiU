#!/usr/bin/env python3
"""Usa il ramo timezone portabile già presente in spdlog 1.10.0 su newlib Wii U."""
from pathlib import Path
import hashlib
import sys
OLD_BLOB="c3bf691ca2e55102546776b4fd37bd6b63ed212f"
NEW_BLOB="24c215f28ddb3d815becca382d047822572aa1d0"
OLD=b"#    if defined(sun) || defined(__sun) || defined(_AIX) || (!defined(_BSD_SOURCE) && !defined(_GNU_SOURCE))"
NEW=b"#    if defined(__WIIU__) || defined(sun) || defined(__sun) || defined(_AIX) || (!defined(_BSD_SOURCE) && !defined(_GNU_SOURCE))"

def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()

def apply(data):
    if blob(data)!=OLD_BLOB or data.count(OLD)!=1:
        raise ValueError("spdlog os-inl.h upstream non corrispondente")
    changed=data.replace(OLD,NEW)
    if blob(changed)!=NEW_BLOB:
        raise ValueError("Patch spdlog non corrispondente")
    return changed

def main():
    source=Path(sys.argv[1])/"include/spdlog/details/os-inl.h"
    data=source.read_bytes()
    source.write_bytes(apply(data))
    print("spdlog include/spdlog/details/os-inl.h")
    print("source_blob="+OLD_BLOB)
    print("patched_blob="+NEW_BLOB)
    print("Wii U: ramo portabile calcolo offset GMT originale; tm_gmtoff assente in newlib")
if __name__=="__main__":
    main()
