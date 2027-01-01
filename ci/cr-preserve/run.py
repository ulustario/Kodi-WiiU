#!/usr/bin/env python3
"""Same-build RPX with previously qualified combined runtime."""
import argparse,hashlib,json,re,sys
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CI/"cemu-combined-sd-views"))
from verify_combined_package import verify
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher,install_runtime_deps as deps
P="KODI_CR_PROBE_"
EXIT="The title terminated the process by calling coreinit.exit("
BINARY="6972caa8ed0e9d581570d3af7d701a3b9014a28ca96c92eac9f49018ef2be39c"
MANIFEST="a31512e8df786afdf4101cdfe655bdc50be73ae14e3086010b43b9d10186c863"
PINS={CI/"cemu-verified-runtime/launcher.py":"377ce16919dbc5c7e5fe3faf7d8e4f359574fc42",CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",CI/"cemu-combined-sd-views/verify_combined_package.py":"b4914ee1194d247409cb5167a659bdad4fdee916"}
def provider(package):
 for path,want in PINS.items():
  b=path.read_bytes()
  assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==want
 assert verify(package)==(BINARY,MANIFEST)
 return BINARY,MANIFEST
def title(raw):
 h=0x3416dcbf
 for v in raw:h=(((h<<3)|(h>>29))+v)&0xffffffff
 return f"ffffffff{h:08x}"
def artifact(path,source):
 expected={"cr-preserve.rpx","disasm.txt","elf.txt","source-commit.txt","toolchain.txt"}
 actual={}
 for row in (path/"SHA256SUMS").read_text().splitlines():
  d,n=row.split(None,1);n=n.strip()
  assert n in expected and n not in actual and not (path/n).is_symlink()
  assert hashlib.sha256((path/n).read_bytes()).hexdigest()==d
  actual[n]=d
 assert set(actual)==expected and (path/"source-commit.txt").read_text().strip()==source
 raw=(path/"cr-preserve.rpx").read_bytes()
 assert raw[:7]==b"\x7fELF\x01\x02\x01" and raw[16:20]==b"\xfe\x01\x00\x14"
 return actual["cr-preserve.rpx"],title(raw)
def classify(log,mode,tid):
 rows=log.splitlines()
 actual=[x.split("[OSConsole] ",1)[1].strip() for x in rows if "[OSConsole] "+P in x]
 expected=[P+"BEGIN rounds=4096 cases=12 backward=3"]+[P+f"CHECK rounds={i} preserve={12*i} backward={3*i}" for i in [1,64,1024,4096]]+[P+"PASS rc=0"]
 exits=[(i,x) for i,x in enumerate(rows) if EXIT in x]
 terminal=[i for i,x in enumerate(rows) if "[OSConsole] "+P+"PASS rc=0" in x]
 titles=[(i,x) for i,x in enumerate(rows) if "Generated placeholder TitleId: " in x]
 return actual==expected and len(exits)==len(terminal)==len(titles)==1 and titles[0][1].endswith(tid) and titles[0][0]<terminal[0]<exits[0][0] and exits[0][1].endswith("coreinit.exit(0)") and launcher.mode_verified(log,mode,lambda x:P+"BEGIN" in x) and not any(x in log for x in ("CEMU_PPC_TRAP_TAKEN","Segmentation fault"))
def main():
 a=argparse.ArgumentParser()
 a.add_argument("--package",type=Path,required=True);a.add_argument("--output",type=Path,required=True)
 a.add_argument("--install-only",action="store_true");a.add_argument("--artifact",type=Path)
 a.add_argument("--source");a.add_argument("--mode",choices=["jit","interp"])
 a=a.parse_args();provider(a.package)
 if a.install_only:
  deps.CEMU_SHA=BINARY;deps.MANIFEST_SHA=MANIFEST
  sys.argv=[sys.argv[0],"--package",str(a.package),"--output",str(a.output)]
  deps.main();return 0
 sha,tid=artifact(a.artifact,a.source)
 d=json.loads((a.output/"runtime-deps-proof.json").read_text())
 assert (d.get("runtime_only"),d.get("provider_binary_sha256"),d.get("provider_manifest_sha256"))==(True,BINARY,MANIFEST)
 assert set(d.get("actual_direct_sonames",{}))==set(deps.SONAMES)
 launcher.verify_patched_package=provider
 launcher.CEMU_SHA=BINARY;launcher.MANIFEST_SHA=MANIFEST
 r=launcher.run_guest(a.package,a.artifact/"cr-preserve.rpx",a.output,a.mode,240,lambda l:bool(re.search(re.escape(EXIT)+r"\d+\)",l)))
 log=r.pop("log")
 passed=classify(log,a.mode,tid) and r["host_process_rc"]==0 and r["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED")
 r.update(ok=passed,mode=a.mode,rpx_sha256=sha,title=tid,source=a.source,physical_verified=False)
 (a.output/"summary.json").write_text(json.dumps(r,indent=2))
 print(r)
 return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
