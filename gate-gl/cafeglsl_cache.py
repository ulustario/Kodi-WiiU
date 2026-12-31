#!/usr/bin/env python3
"""Cache minima e verificata del solo libCafeGLSL.a nativo Wii U."""
import argparse
import contextlib
import io
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

CAFE_PIN="fc444366ecf038914385e88dc2cc7903ef058a67"
GX_PIN="25fb14263e510e44e42ee523c5619dbfd0cd866e"
TRACE_SHA="c881ffd329fe87fa55a6bf8368b6bc3b64cdb51b8333ef9e7f1ec78fe6190ba5"
CONTAINER="devkitpro/devkitppc@sha256:f97cca81c09ce3a24ebb34cc3e0eb515a9d0490ae3c8be6f1d8e7f4960f17170"
ARCHIVE="libcafeglsl.a"
MANIFEST="manifest.json"
MAX_BYTES=128*1024*1024
FORMAT=1

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def out(*argv):
    return subprocess.check_output([str(x) for x in argv],text=True).strip()

def canonical(data):
    return (json.dumps(data,sort_keys=True,indent=2)+"\n").encode()

def fingerprint(cafe,root):
    if os.environ.get("GL_CONTAINER_IMAGE")!=CONTAINER:
        raise ValueError("Cache consentita soltanto nel container fissato")
    if out("git","-C",cafe,"rev-parse","HEAD")!=CAFE_PIN:
        raise ValueError("Pin CafeGLSL inatteso")
    dkp=Path(os.environ["DEVKITPPC"]); bin=dkp/"bin"
    tools={}
    for name in ("gcc","g++","as","ar","ranlib","ld","nm"):
        p=bin/("powerpc-eabi-"+name)
        tools[name]=sha(p)
    gcc=bin/"powerpc-eabi-gcc";gxx=bin/"powerpc-eabi-g++"
    if out(gcc,"-dumpmachine")!="powerpc-eabi":
        raise ValueError("Compilatore inatteso")
    for name,cmd in (("cc1",gcc),("cc1plus",gxx)):
        p=Path(out(cmd,"-print-prog-name="+name))
        if not p.is_absolute():p=Path(shutil.which(str(p)) or "")
        if not p.is_file():raise ValueError("Backend compiler non trovato")
        tools[name]=sha(p)
    tools["libgcc"]=sha(Path(out(gcc,"-print-libgcc-file-name")))
    host={}
    for name in ("meson","ninja","python3","bison","flex","pkg-config","g++","git"):
        host[name]=out(name,"--version").splitlines()[0]
    # Generatori effettivi e pacchetti toolchain nel container immutabile.
    host["python_packages"]=out("python3","-c",
        "import mako,yaml,packaging;print(mako.__version__,yaml.__version__,packaging.__version__)")
    return {"format":FORMAT,"cafe":CAFE_PIN,"gx2gl":GX_PIN,"container":CONTAINER,
            "trace_sha256":TRACE_SHA,"compiler":tools,"host":host,
            "packages":out("dkp-pacman","-Q").splitlines(),
            "compile_environment":{k:os.environ.get(k) for k in ("CC","CXX","CFLAGS","CXXFLAGS","CPPFLAGS","LDFLAGS","SOURCE_DATE_EPOCH")},
            "scripts":{"provider_trace.py":sha(root/"provider_trace.py"),
                       "build_cafeglsl.sh":sha(root/"build_cafeglsl.sh"),
                       "cafeglsl_cache.py":sha(root/"cafeglsl_cache.py"),
                       "meson-cross.sh":sha(cafe/"cafecompiler/meson-cross.sh"),
                       "CafeGLSLCompiler.h":sha(cafe/"cafecompiler/CafeGLSLCompiler.h")}}

def check_pinned_key(cafe,root,keyfile,trace):
    actual=canonical(fingerprint(cafe,root))
    if actual!=keyfile.read_bytes():raise ValueError("Provenance compiler/config diversa dal key file")
    if sha(trace)!=TRACE_SHA:raise ValueError("Provider trace non corrispondente al pin")

def check_archive(archive):
    size=archive.stat().st_size
    if not 8<size<=MAX_BYTES:raise ValueError("Archivio fuori limite")
    data=archive.read_bytes()
    if data[:8]!=b"!<arch>\n":raise ValueError("Archivio ar non autonomo")
    pos=8;count=0
    while pos<len(data):
        header=data[pos:pos+60]
        if len(header)!=60 or header[58:60]!=b"`\n":raise ValueError("Intestazione ar troncata")
        name=header[:16].decode("ascii").strip()
        n=int(header[48:58].decode("ascii").strip())
        pos+=60;end=pos+n
        if n<0 or end>len(data):raise ValueError("Membro ar troncato")
        body=pos
        if name.startswith("#1/"):
            name_bytes=int(name[3:])
            if not 0<=name_bytes<=n:raise ValueError("Nome membro ar fuori limite")
            name=data[pos:pos+name_bytes].rstrip(b"\0").decode("ascii")
            body+=name_bytes
        if name not in ("/","//","/SYM64/","__.SYMDEF","__.SYMDEF SORTED"):
            elf=data[body:min(body+20,end)]
            if len(elf)!=20 or elf[:7]!=b"\x7fELF\x01\x02\x01" or struct.unpack(">HH",elf[16:20])!=(1,20):
                raise ValueError("Membro non ELF32 BE PPC ET_REL: "+name)
            count+=1
        if n&1 and data[end:end+1]!=b"\n":raise ValueError("Padding ar inatteso")
        pos=end+(n&1)
    if pos!=len(data) or count==0:raise ValueError("Archivio senza oggetti validi")
    return {"archive_sha256":hashlib.sha256(data).hexdigest(),
            "archive_bytes":size,"ppc_elf32be_rel_members":count}

def verify(cache,keyfile):
    archive=cache/ARCHIVE; manifest=cache/MANIFEST
    if cache.is_symlink() or archive.is_symlink() or manifest.is_symlink():
        raise ValueError("Cache con link simbolici")
    if {p.name for p in cache.iterdir()}!={ARCHIVE,MANIFEST}:
        raise ValueError("La cache contiene file inattesi")
    proof=check_archive(archive)
    expected={"format":FORMAT,"fingerprint_sha256":sha(keyfile),"fingerprint":json.loads(keyfile.read_bytes()),**proof}
    if manifest.read_bytes()!=canonical(expected):raise ValueError("Manifest o checksum archivio incoerente")
    return archive,proof

def package(cache,keyfile,archive):
    if archive.stat().st_size>MAX_BYTES:
        print("KODI_CAFE_CACHE_SKIP_OVERSIZE",archive.stat().st_size)
        return
    proof=check_archive(archive)
    if cache.exists():
        try:
            old,oldproof=verify(cache,keyfile)
            if oldproof==proof:
                print("KODI_CAFE_CACHE_ALREADY_VERIFIED",json.dumps(proof,sort_keys=True))
                return
        except (OSError,ValueError,TypeError):
            pass
        # Solo la directory dedicata del runner, mai sorgenti/build.
        if cache.is_symlink() or not cache.is_dir():
            print("KODI_CAFE_CACHE_SKIP_UNEXPECTED_PATH")
            return
        members=list(cache.iterdir())
        if any(p.name not in (ARCHIVE,MANIFEST) or not p.is_file() or p.is_symlink() for p in members):
            print("KODI_CAFE_CACHE_SKIP_UNEXPECTED_FILES")
            return
        for p in members:p.unlink()
    cache.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(archive,cache/ARCHIVE)
    (cache/MANIFEST).write_bytes(canonical({"format":FORMAT,"fingerprint_sha256":sha(keyfile),
        "fingerprint":json.loads(keyfile.read_bytes()),**proof}))
    verify(cache,keyfile)
    print("KODI_CAFE_CACHE_PACKAGED",json.dumps(proof,sort_keys=True))

def restore(cache,keyfile,dst):
    if not cache.is_dir():
        print("KODI_CAFE_CACHE_MISS")
        return False
    try:
        archive,proof=verify(cache,keyfile)
    except (OSError,ValueError,TypeError) as e:
        print("KODI_CAFE_CACHE_REJECTED",str(e))
        return False
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(archive,dst)
    if check_archive(dst)!=proof:raise ValueError("Copia archivio/cache incoerente")
    print("KODI_CAFE_CACHE_RESTORED",json.dumps(proof,sort_keys=True))
    return True

def self_test():
    def member(name,body):
        h=f"{name:<16}{0:<12}{0:<6}{0:<6}{644:<8}{len(body):<10}`\n".encode()
        return h+body+(b"\n" if len(body)&1 else b"")
    elf=b"\x7fELF\x01\x02\x01"+bytes(9)+struct.pack(">HH",1,20)
    good=b"!<arch>\n"+member("/",b"index")+member("obj.o/",elf)
    with tempfile.TemporaryDirectory() as d:
        d=Path(d); a=d/"a.a";key=d/"key.json";cache=d/"cache";dst=d/"copied.a"
        key.write_bytes(canonical({"test":True}))
        a.write_bytes(good)
        assert check_archive(a)["ppc_elf32be_rel_members"]==1
        package(cache,key,a);assert restore(cache,key,dst) and dst.read_bytes()==good
        (cache/ARCHIVE).write_bytes(good+b"x")
        assert not restore(cache,key,dst)
        for bad in (b"!<thin>\n",good[:-1],good.replace(struct.pack(">HH",1,20),struct.pack(">HH",1,3))):
            a.write_bytes(bad)
            try: check_archive(a)
            except ValueError:pass
            else:raise RuntimeError("Archivio negativo accettato")
        a.write_bytes(good);package(cache,key,a)
        key.write_bytes(canonical({"test":False}))
        assert not restore(cache,key,dst)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=("key","validate-key","restore","package","verify","self-test"))
    p.add_argument("paths",type=Path,nargs="*")
    a=p.parse_args()
    args=a.paths
    if a.command=="self-test":
        with contextlib.redirect_stdout(io.StringIO()):self_test()
        print("KODI_CAFE_CACHE_HOST_TEST_PASS (solo classificatore)")
    elif a.command=="key":
        cafe,root,keyfile=args
        keyfile.write_bytes(canonical(fingerprint(cafe,root)))
        print("cafe-wiiu-static-v1-"+sha(keyfile))
    elif a.command=="validate-key":check_pinned_key(*args)
    elif a.command=="restore":raise SystemExit(0 if restore(*args) else 1)
    elif a.command=="package":package(*args)
    elif a.command=="verify":
        _,proof=verify(*args);print("KODI_CAFE_CACHE_VERIFIED",json.dumps(proof,sort_keys=True))

if __name__=="__main__":main()
