#!/usr/bin/env python3
"""Immutable combined CR+VFS provider, qualified 17/17; no provider rebuild."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import sys

CI=Path(__file__).resolve().parents[1]
RUN=53149278761
SOURCE='c04a76ddee57120d10a0f2b0d5352e0406631f06'
BINARY='4042a7ca23fa8a604981875b8ddb67e847dfb06814f82b67020418eb86b84973'
MANIFEST='f6a3ed77182dd6f9ea8c5d1420742b27aac9647616efb2e1843fa4100724ca5c'
VERIFIER=CI/'cemu-combined-vfs-truncate/verify_combined_package.py'
VERIFIER_SHA='d3c0badcdf84729b1e139e9c106e08d2bdf52f9f321ecb507f8144a28dc55913'
LAUNCHER=CI/'cemu-verified-runtime/launcher.py'
LAUNCHER_SHA='540e5dda996a198341faae11fa65f4b1f28d3e80c1ed8093d017c0581d3178f0'
DEPS=CI/'cemu-verified-runtime/install_runtime_deps.py'
DEPS_SHA='f4377d42d8bc65b44ca486b2c252683356dce52adac77c108f02e9a657382939'


def check(path,sha):
    if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError('Pin source non corrispondente: '+path.name)


def load(name,path,digest):
    check(path,digest);spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def verify(package):
    verifier=load('qualified_combined_verifier',VERIFIER,VERIFIER_SHA)
    actual=verifier.verify(Path(package).resolve())
    if actual!=(BINARY,MANIFEST):raise ValueError('Provider qualificato non corrispondente')
    return actual


def launcher(package):
    verify(package);check(LAUNCHER,LAUNCHER_SHA)
    sys.path.insert(0,str(LAUNCHER.parent));import launcher as original
    original.verify_patched_package=verify
    original.CEMU_SHA,original.MANIFEST_SHA=BINARY,MANIFEST
    return original


def install(package,output):
    verify(package);deps=load('qualified_runtime_deps',DEPS,DEPS_SHA)
    deps.CEMU_SHA=BINARY;deps.MANIFEST_SHA=MANIFEST
    sys.argv=[str(DEPS),'--package',str(package),'--output',str(output)];deps.main()


def main():
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path);p.add_argument('--install-only',action='store_true');a=p.parse_args()
    if a.install_only:
        if not a.output:p.error('output richiesto')
        install(a.package,a.output)
    else:verify(a.package)

if __name__=='__main__':main()
