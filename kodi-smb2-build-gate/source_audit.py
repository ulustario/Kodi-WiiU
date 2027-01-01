#!/usr/bin/env python3
"""Verify the exact public upstream source trees. Never executes SMB."""
import argparse,subprocess
from pathlib import Path
LIB="62a861a043fadb69ee375464efb17e94099f8f76"
ADDON="cb5f09c2f34c22bbf65339d5fe23cba3e5e194b9"
LIB_FILES={
 "CMakeLists.txt":"9724bc61801e9fdc23e3964de5886cfa422100be",
 "lib/CMakeLists.txt":"d33c27de0e9a9f1fb947b516235e24ee3595e0ce",
 "cmake/ConfigureChecks.cmake":"5367602a5398c7f28dc1f044762a5528768bb396",
 "Makefile.platform":"a769a068154587e454e30a8a21b23556dc916707",
 "lib/init.c":"92d00f8d156a53cd1abf0b125902c50287c754ca",
 "include/smb2/libsmb2.h":"a67535899761f4858c5e1056be7532315b61062a",
 "include/smb2/libsmb2-share-enum.h":"c25f237cb45d4dcc29d7794e3af9d8d7c052a267",
 "tests/utf8-unit.c":"db538682be9efb7485be96e1b39d65817c25bd1b",
 "tests/timestamps-unit.c":"e264be6e0a41c1fde7439f6ee0266dcf75338827",
 "COPYING":"f8e46acaed28f7be2ae564b5440b24488f706a49",
 "LICENCE-LGPL-2.1.txt":"4362b49151d7b34ef83b3067a8f9c9f877d72a0e"}
ADDON_FILES={
 "CMakeLists.txt":"c77f643a9a0bc4a0f14e9dcfd95e41963a4759c9",
 "depends/windows/smb2/smb2.txt":"d44d9e35e35eb53cd9fbfeffdad0637c7deccebf",
 "src/SMBSession.cpp":"ba5c9a97d7052ad72e3cc05032049afb1ac1b559",
 "src/SMBSession.h":"4df0326c4104e3e2d900938a04742864eea6309b",
 "src/SMBFile.cpp":"5f456c557f6154c8ea2e2dc25634f632df8076c4",
 "vfs.smb2/addon.xml.in":"72c702e985a8d094d046bfc98cdca413da846341",
 "LICENSE.md":"b017086e9cc85586256dafcecd04c8caf13239ab"}
def audit(root,commit,files):
 def git(*args):return subprocess.check_output(["git","-c","safe.directory="+str(root.resolve()),"-C",str(root),*args],text=True).strip()
 if git("rev-parse","HEAD")!=commit:raise ValueError("Commit non corrispondente")
 subprocess.run(["git","-c","safe.directory="+str(root.resolve()),"-C",str(root),"diff","--quiet","HEAD","--"],check=True)
 for name,want in files.items():
  if git("hash-object",name)!=want:raise ValueError("File originale modificato "+name)
  print(commit,name,want)
def main():
 p=argparse.ArgumentParser();p.add_argument("--lib",required=True,type=Path);p.add_argument("--addon",required=True,type=Path);a=p.parse_args()
 audit(a.lib,LIB,LIB_FILES);audit(a.addon,ADDON,ADDON_FILES)
 print("KODI_SMB2_SOURCE_AUDIT_PASS libsmb2=7.0.0 omega=21.0.0 addon_original_dependency=afedchin/v2.0.0b")
if __name__=="__main__":main()
