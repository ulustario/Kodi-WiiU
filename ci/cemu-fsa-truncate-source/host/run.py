#!/usr/bin/env python3
"""Offline source identity and real host file regression. Does not build Cemu."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def run(cmd, **kwargs):
    subprocess.run(cmd, check=True, **kwargs)
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="exact Cemu a6fb0a48 source tree")
    args = parser.parse_args()
    source = args.source.resolve()
    rows = [line.split() for line in (root/"source-manifest.txt").read_text().splitlines()]
    assert len(rows) == 8 and len({r[0] for r in rows}) == 8
    for name,before,after in rows:
        path=Path(name)
        assert not path.is_absolute() and ".." not in path.parts
        if sha(source/path) != before:
            raise RuntimeError(f"unqualified source: {name}")
    with tempfile.TemporaryDirectory(prefix="cemu-truncate-source-") as tmp:
        temp=Path(tmp)
        for name,_,_ in rows:
            out=temp/name
            out.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source/name,out)
        run(["git","apply","--check",str(root/"truncate.patch")],cwd=temp)
        run(["git","apply",str(root/"truncate.patch")],cwd=temp)
        for name,_,after in rows:
            if sha(temp/name) != after:
                raise RuntimeError(f"unqualified patched source: {name}")
        # The exact real upstream FileStream implementation is compiled in full.
        # Extract the three changed host/FSC members verbatim; small local types
        # model only the Cemu-specific surrounding types and lock contract.
        method_specs=(
            ("fscDeviceHostFS.cpp","bool FSCVirtualFile_Host::fscSetFileLength","bool FSCVirtualFile_Host::fscDirNext"),
            ("fscDeviceHostFS.cpp","uint32 FSCVirtualFile_Host::fscReadData","void FSCVirtualFile_Host::fscSetSeek"),
            ("fsc.cpp","FSCTruncateResult fsc_setFileLength","/*\n * Returns true if the file object is a directory"),
        )
        text=""
        for file,start,end in method_specs:
            body=(temp/"src/Cafe/Filesystem"/file).read_text()
            i=body.index(start)
            text+=body[i:body.index(end,i)]
        (temp/"host_methods.inc").write_text(text)
        for mode,flags in (("normal",["-O2"]),("ubsan",["-O1","-g","-fsanitize=undefined","-fno-sanitize-recover=all"])):
            exe=temp/mode
            run(["g++","-std=c++20","-Wall","-Wextra","-Werror",*flags,
                 "-I"+str(root/"host"),"-I"+str(temp),"-I"+str(temp/"src"),
                 str(temp/"src/Common/unix/FileStream_unix.cpp"),str(root/"host/test.cpp"),"-o",str(exe)])
            run([str(exe)])
        run(["git","apply","--reverse","--check",str(root/"truncate.patch")],cwd=temp)
    print("CEMU_FSA_TRUNCATE_SOURCE_IDENTITY_PASS files=8 host_normal=1 host_ubsan=1")
if __name__=="__main__":
    main()
