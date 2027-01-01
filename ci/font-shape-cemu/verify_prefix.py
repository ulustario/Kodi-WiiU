#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Verifica il solo prefisso statico nativo qualificato, senza eseguirlo."""
import argparse,hashlib,io,re,tarfile
from pathlib import Path,PurePosixPath
ARCHIVE="63f7d1bd1c1f4916ae876905e0037325fd4096b3fab2f19fb1220976e4567de0"
MANIFEST="3d3ce80b53d92cc72935c79c7987442fbcc15d1611f87dda0c912b4408de7451"
IDENTITY="6993ced79aefdee986d3c23a504235649a86ca6e8c0c4107cf399675144d6550"
CACHE_KEY="wiiu-font-ft2132-hb830-ppc-f97cca81c09c-"+IDENTITY+"-"+MANIFEST
def sha(data):return hashlib.sha256(data).hexdigest()
def names(manifest):
 if sha(manifest)!=MANIFEST:raise ValueError("Manifest prefix mismatch")
 result={}
 for row in manifest.decode().splitlines():
  digest,name=row.split(None,1);p=PurePosixPath(name)
  if not re.fullmatch(r"[a-f0-9]{64}",digest) or p.is_absolute() or ".." in p.parts or p.parts[0] not in ("include","lib","licenses") or name in result:raise ValueError("Invalid manifest entry")
  result[name]=digest
 if len(result)!=94 or {n for n in result if n.startswith("lib/")}!={"lib/libfreetype.a","lib/libharfbuzz.a"}:raise ValueError("Unexpected prefix inventory")
 return result
def verify_bytes(files):
 if sha(files["identity.txt"])!=IDENTITY:raise ValueError("Identity mismatch")
 want=names(files["installed.sha256"])
 if set(files)!=set(want)|{"identity.txt","installed.sha256"}:raise ValueError("Prefix inventory mismatch")
 for n,d in want.items():
  if sha(files[n])!=d:raise ValueError("Prefix file mismatch "+n)
 return want
def verify_directory(root):
 if root.is_symlink() or not root.is_dir():raise ValueError("Invalid prefix")
 files={}
 for f in root.rglob("*"):
  if f.is_symlink() or not (f.is_file() or f.is_dir()):raise ValueError("Invalid prefix node")
  if f.is_file():files[f.relative_to(root).as_posix()]=f.read_bytes()
 return verify_bytes(files)
def extract(archive,root):
 raw=archive.read_bytes()
 if sha(raw)!=ARCHIVE:raise ValueError("Archive mismatch")
 files={}
 with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
  for member in t.getmembers():
   p=PurePosixPath(member.name)
   if p.is_absolute() or ".." in p.parts or not(member.isdir() or member.isfile()):raise ValueError("Invalid archive node")
   if member.isdir():continue
   n=p.as_posix()
   if n in files or member.size>64*1024*1024:raise ValueError("Invalid archive file")
   files[n]=t.extractfile(member).read()
 verify_bytes(files)
 root.mkdir(parents=True,exist_ok=False)
 for n,data in files.items():
  dst=root/n;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
 return verify_directory(root)
def main():
 p=argparse.ArgumentParser();p.add_argument("--archive",type=Path);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
 want=extract(a.archive,a.directory) if a.archive else verify_directory(a.directory)
 print("KODI_FONT_PREFIX_VERIFIED files="+str(len(want))+" key="+CACHE_KEY)
if __name__=="__main__":main()
