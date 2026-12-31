#!/usr/bin/env python3
"""Dipendenze runtime soltanto per il Cemu trap-only immutabile.
Mappa verificata dai DT_NEEDED dell'ELF e dal Contents-amd64.gz Ubuntu Noble;
non installa compilatori, header o pacchetti di sviluppo.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

# https://archive.ubuntu.com/ubuntu/dists/noble/Contents-amd64.gz
# SHA256 pubblicato anche in https://archive.ubuntu.com/ubuntu/dists/noble/InRelease
INDEX_SHA="c8718dbbacd1ab72675513cf0674ff9921fcf781d9f49c4c0eaf68a49c18adc1"
CEMU_SHA="0b5909b7c634d3c2bb511ce3a702717cb208ca170f1049155db250699d36ddb8"
MANIFEST_SHA="4251bc0743846a40ee7d61900ee8ca5d25650bb3ed1075704e77ea4a6372e620"
SONAMES={
    "ld-linux-x86-64.so.2": "libc6",
    "libGLX.so.0": "libglx0",
    "libOpenGL.so.0": "libopengl0",
    "libSDL2-2.0.so.0": "libsdl2-2.0-0",
    "libX11.so.6": "libx11-6",
    "libXrender.so.1": "libxrender1",
    "libatk-1.0.so.0": "libatk1.0-0t64",
    "libbluetooth.so.3": "libbluetooth3",
    "libboost_atomic.so.1.83.0": "libboost-atomic1.83.0",
    "libboost_filesystem.so.1.83.0": "libboost-filesystem1.83.0",
    "libboost_nowide.so.1.83.0": "libboost-nowide1.83.0",
    "libboost_program_options.so.1.83.0": "libboost-program-options1.83.0",
    "libc.so.6": "libc6",
    "libcairo-gobject.so.2": "libcairo-gobject2",
    "libcairo.so.2": "libcairo2",
    "libcrypto.so.3": "libssl3t64",
    "libcurl.so.4": "libcurl4t64",
    "libfmt.so.9": "libfmt9",
    "libgcc_s.so.1": "libgcc-s1",
    "libgdk-3.so.0": "libgtk-3-0t64",
    "libgdk_pixbuf-2.0.so.0": "libgdk-pixbuf-2.0-0",
    "libgio-2.0.so.0": "libglib2.0-0t64",
    "libglib-2.0.so.0": "libglib2.0-0t64",
    "libgobject-2.0.so.0": "libglib2.0-0t64",
    "libgtk-3.so.0": "libgtk-3-0t64",
    "libharfbuzz.so.0": "libharfbuzz0b",
    "libhidapi-hidraw.so.0": "libhidapi-hidraw0",
    "libm.so.6": "libc6",
    "libpango-1.0.so.0": "libpango-1.0-0",
    "libpangocairo-1.0.so.0": "libpangocairo-1.0-0",
    "libpng16.so.16": "libpng16-16t64",
    "libpugixml.so.1": "libpugixml1v5",
    "libspeexdsp.so.1": "libspeexdsp1",
    "libssl.so.3": "libssl3t64",
    "libstdc++.so.6": "libstdc++6",
    "libusb-1.0.so.0": "libusb-1.0-0",
    "libwx_baseu-3.2.so.0": "libwxbase3.2-1t64",
    "libwx_gtk3u_core-3.2.so.0": "libwxgtk3.2-1t64",
    "libwx_gtk3u_gl-3.2.so.0": "libwxgtk-gl3.2-1t64",
    "libwx_gtk3u_propgrid-3.2.so.0": "libwxgtk3.2-1t64",
    "libwx_gtk3u_xrc-3.2.so.0": "libwxgtk3.2-1t64",
    "libz.so.1": "zlib1g",
    "libzip.so.4": "libzip4t64",
}
TOOLS=("xvfb","xauth","mesa-vulkan-drivers","libgl1-mesa-dri","libvulkan1","pulseaudio","pulseaudio-utils")
APT_ARGS=["-o","Acquire::Retries=1","-o","Acquire::http::Timeout=20","-o","Acquire::https::Timeout=20","-o","Dpkg::Use-Pty=0"]
def run(args):return subprocess.check_output(args,text=True)
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def direct(binary):
    rows=re.findall(r"\(NEEDED\).*\[(.*?)\]",run(["readelf","-d",str(binary)]))
    if len(rows)!=len(set(rows)) or set(rows)!=set(SONAMES):raise ValueError("DT_NEEDED inattesi")
    return rows
def installed(package):
    result=subprocess.run(["dpkg-query","-W","-f=${db:Status-Abbrev}\t${Version}\t${Architecture}",package],
                          text=True,capture_output=True)
    if result.returncode:return None
    status,version,arch=result.stdout.split("\t")
    return (version,arch) if status.strip()=="ii" else None
def apt(task,seconds):
    return subprocess.run(["sudo","env","DEBIAN_FRONTEND=noninteractive","timeout","--kill-after=20s",str(seconds),
                           "apt-get",*APT_ARGS,*task],check=False).returncode
def install(packages):
    missing=[p for p in packages if installed(p) is None]
    print("CEMU_RUNTIME_PACKAGES",len(packages),"MISSING",len(missing)," ".join(missing),flush=True)
    if not missing:return missing
    # Primo tentativo senza aggiornare l'intero indice del runner, se
    # i candidati sono gia' noti. Un solo update/retry limitato in caso di
    # indici assenti/obsoleti. Timeout non e' PASS.
    def candidate(p):
        return bool(re.search(r"Candidate:\s+(?!\(none\))\S+",run(["apt-cache","policy",p])))
    command=["install","-y","--no-install-recommends",*missing]
    if all(candidate(p) for p in missing) and apt(command,180)==0:return missing
    if apt(["update","-o","APT::Update::Error-Mode=any"],180)!=0:raise RuntimeError("Aggiornamento apt runtime fallito/timeout")
    if apt(command,300)!=0:raise RuntimeError("Installazione apt runtime fallita/timeout")
    return missing
def verify(binary,rows,out):
    log=run(["ldd",str(binary)])
    (out/"ldd.txt").write_text(log)
    if "not found" in log:raise ValueError("Dipendenze ldd mancanti")
    paths={}
    for line in log.splitlines():
        # SONAME => path (address), oppure loader come path assoluto.
        m=re.match(r"\s*(\S+)\s+=>\s+(\S+)\s+\(",line)
        if m:paths[m[1]]=Path(m[2])
        else:
            m=re.match(r"\s*(/\S+)\s+\(",line)
            if m:
                p=Path(m[1]);paths[p.name]=p
    proof={}
    for name in rows:
        package=SONAMES[name]
        ver=installed(package)
        if ver is None or ver[1]!="amd64":raise ValueError("Pacchetto nativo inatteso "+package)
        expected=Path("/usr/lib/x86_64-linux-gnu")/name
        actual=paths.get(name)
        if actual is None or not actual.is_file() or not expected.is_file() or actual.resolve()!=expected.resolve():
            raise ValueError("Percorso SONAME inatteso "+name)
        listed=set(run(["dpkg-query","-L",package]).splitlines())
        if str(expected) not in listed and str(actual) not in listed:
            raise ValueError("SONAME non appartenente al pacchetto "+package)
        proof[name]={"package":package,"version":ver[0],"architecture":ver[1],"loaded_path":str(actual)}
    return proof
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--package",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    package=a.package.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    osrel=Path("/etc/os-release").read_text()
    if not re.search(r'^ID=ubuntu$',osrel,re.M) or not re.search(r'^VERSION_ID="?24\.04"?$',osrel,re.M):
        raise ValueError("Usare Ubuntu 24.04")
    if run(["dpkg","--print-architecture"]).strip()!="amd64":raise ValueError("Host amd64 richiesto")
    binary=package/"Cemu"
    if digest(binary)!=CEMU_SHA or digest(package/"SHA256SUMS")!=MANIFEST_SHA:
        raise ValueError("Provider trap-only non corrispondente")
    rows=direct(binary)
    packages=sorted(set(SONAMES.values())|set(TOOLS))
    started=time.monotonic()
    missing=install(packages)
    elapsed=round(time.monotonic()-started,3)
    binary.chmod(0o755)
    proof=verify(binary,rows,out)
    for tool in ("xvfb-run","Xvfb","xauth","pulseaudio"):
        if shutil.which(tool) is None:raise ValueError("Tool runtime mancante "+tool)
    icd=list(Path("/usr/share/vulkan/icd.d").glob("lvp_icd*.json"))
    if len(icd)!=1:raise ValueError("Lavapipe ICD assente/ambiguo")
    extra={}
    for package in TOOLS:
        ver=installed(package)
        if ver is None:raise ValueError("Pacchetto runtime mancante "+package)
        extra[package]={"version":ver[0],"architecture":ver[1]}
    result={"runtime_only":True,"provider_binary_sha256":CEMU_SHA,"provider_manifest_sha256":MANIFEST_SHA,
            "ubuntu_contents_index_sha256":INDEX_SHA,"actual_direct_sonames":proof,"extra_runtime_packages":extra,
            "missing_before_install":missing,"elapsed_install_seconds":elapsed,"lavapipe_icd":str(icd[0])}
    (out/"runtime-deps-proof.json").write_text(json.dumps(result,indent=2))
    print("CEMU_RUNTIME_DEPS_VERIFIED sonames="+str(len(proof))+" packages="+str(len(packages))+
          " initially_missing="+str(len(missing))+" install_seconds="+str(elapsed))
if __name__=="__main__":main()
