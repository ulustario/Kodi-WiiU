#!/usr/bin/env python3
"""Differenziale font nativo, oracolo host byte-esatto e provider qualificato."""
import argparse,hashlib,importlib.util,json,re,shutil,sys,tempfile
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={
 CI/"cemu-verified-runtime/launcher.py":"377ce16919dbc5c7e5fe3faf7d8e4f359574fc42",
 CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
 CI/"cemu-combined-vfs-truncate/verify_combined_package.py":"de53501da6fd0ea1313b0daa109345893040007c",
 CI.parent/"kodi-font-shape-gate/oracle.py":"35acb93f7036205158287ae397d1c45b3f598087",
}
PROVIDER_RUN=53149278761
PROVIDER_SHA="4042a7ca23fa8a604981875b8ddb67e847dfb06814f82b67020418eb86b84973"
PROVIDER_MANIFEST="f6a3ed77182dd6f9ea8c5d1420742b27aac9647616efb2e1843fa4100724ca5c"
EXIT="The title terminated the process by calling coreinit.exit("
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def blob(p):
 raw=Path(p).read_bytes()
 return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def validate_pins():
 for p,want in PINS.items():
  if blob(p)!=want:raise ValueError("Sorgente verificatore/oracolo inattesa: "+str(p))
def title_id(data):
 h=0x3416dcbf
 for v in data:h=(((h<<3)|(h>>29))+v)&0xffffffff
 return f"ffffffff{h:08x}"
def verify_artifact(artifact,pin):
 for name,digest in pin["hashes"].items():
  p=artifact/name
  if not p.is_file() or p.is_symlink() or sha(p)!=digest:raise ValueError("Artifact mismatch "+name)
 rpx=artifact/"kodi-font-shape-native.rpx";raw=rpx.read_bytes()
 if len(raw)!=pin["rpx_size"] or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or title_id(raw)!=pin["title"]:raise ValueError("RPX format/title mismatch")
 if (artifact/"source-commit.txt").read_text().splitlines()!=[pin["source"]]:raise ValueError("Source mismatch")
 return rpx
def verify_provider(package):
 sys.path.insert(0,str(CI/"cemu-combined-vfs-truncate"))
 from verify_combined_package import verify
 actual=verify(package)
 if actual!=(PROVIDER_SHA,PROVIDER_MANIFEST):raise ValueError("Provider combinato esterno non corrispondente")
 return actual
def verify_deps(proof,deps):
 if (proof.get("runtime_only"),proof.get("provider_binary_sha256"),proof.get("provider_manifest_sha256"),proof.get("ubuntu_contents_index_sha256"))!=(True,PROVIDER_SHA,PROVIDER_MANIFEST,deps.INDEX_SHA):
  raise ValueError("Runtime proof mismatch")
 rows=proof.get("actual_direct_sonames",{})
 if set(rows)!=set(deps.SONAMES):raise ValueError("SONAME inattesi")
 for name,p in rows.items():
  if p.get("package")!=deps.SONAMES[name] or p.get("architecture")!="amd64" or not p.get("version") or not p.get("loaded_path"):raise ValueError("Runtime package mismatch "+name)
PREFIX="KODI_FONT_"
TERMINAL="KODI_FONT_PASS names=2 glyphs=23 raster=12 actual_ft_hb=1 original_shape=1"
def classify_guest(log,title,mode,oracle,launcher,expected,host_console=""):
 lines=log.splitlines()
 titles=[(i,x) for i,x in enumerate(lines) if "Generated placeholder TitleId: " in x]
 terminal=[i for i,x in enumerate(lines) if "[OSConsole] "+TERMINAL in x]
 exits=[(i,x) for i,x in enumerate(lines) if EXIT in x]
 markers=[x.split("[OSConsole] ",1)[1] for x in lines if "[OSConsole] "+PREFIX in x]
 actual="\n".join(markers)+"\n"
 same=actual.encode()==expected
 semantic=oracle.classify(actual)
 title_valid=len(titles)==1 and titles[0][1].endswith(title) and bool(terminal) and titles[0][0]<terminal[0]
 mode_valid=launcher.mode_verified(log,mode,lambda line:PREFIX+"LIBS " in line)
 exit_valid=len(exits)==len(terminal)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith("coreinit.exit(0)")
 trap_valid=not any(marker in log+"\n"+host_console for marker in ("CEMU_PPC_TRAP_TAKEN","Segmentation fault","Error: signal "))
 return dict(ok=same and semantic and title_valid and mode_valid and exit_valid and trap_valid,host_rows_byte_exact=same,
 oracle_verified=semantic,title_verified=title_valid,mode_verified=mode_valid,guest_exit_verified=exit_valid,
 traps_and_signals_absent=trap_valid,marker_count=len(markers),actual_rows_sha256=hashlib.sha256(actual.encode()).hexdigest(),markers=markers)
def selftest(oracle,launcher,expected):
 oracle.selftest();title="ffffffff12345678"
 for mode in ("jit","interp"):
  cpu=launcher.cpu_probe.DISABLED if mode=="interp" else launcher.cpu_probe.INITIALIZED
  lines=["Generated placeholder TitleId: "+title,cpu]+["[OSConsole] "+x for x in expected.decode().splitlines()]+[EXIT+"0)"]
  log="\n".join(lines)
  assert classify_guest(log,title,mode,oracle,launcher,expected)["ok"]
  for i in range(len(lines)):
   assert not classify_guest("\n".join(lines[:i]+lines[i+1:]),title,mode,oracle,launcher,expected)["ok"]
  assert not classify_guest(log.replace("advance=922","advance=923",1),title,mode,oracle,launcher,expected)["ok"]
  assert not classify_guest(log,title,"jit" if mode=="interp" else "interp",oracle,launcher,expected)["ok"]
  assert not classify_guest(log,title,mode,oracle,launcher,expected,"Error: signal 11")["ok"]
 print("KODI_FONT_NATIVE_CEMU_CLASSIFIER_SELFTEST_PASS")
def run(a):
 validate_pins();verify_provider(a.package)
 sys.path.insert(0,str(CI/"cemu-verified-runtime"))
 import launcher,install_runtime_deps as deps
 if a.install_only:
  deps.CEMU_SHA=PROVIDER_SHA;deps.MANIFEST_SHA=PROVIDER_MANIFEST
  sys.argv=[str(CI/"cemu-verified-runtime/install_runtime_deps.py"),"--package",str(a.package),"--output",str(a.output)]
  deps.main();return True
 spec=importlib.util.spec_from_file_location("font_shape_oracle",CI.parent/"kodi-font-shape-gate/oracle.py")
 oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
 if not all((a.mode,a.artifact,a.pin,a.deps_proof)):raise ValueError("Input immutabili richiesti")
 verify_deps(json.loads(a.deps_proof.read_text()),deps)
 pin=json.loads(a.pin.read_text())
 rpx=verify_artifact(a.artifact,pin);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 expected=(a.artifact/"font-host.log").read_bytes()
 if hashlib.sha256(expected).hexdigest()!="91b8afc43219767a6a58dcb567276fcbb7982cc07a69cc8f1bfd3d1337e6073d":raise ValueError("Host oracle mismatch")
 selftest(oracle,launcher,expected)
 launcher.verify_patched_package=verify_provider
 launcher.CEMU_SHA=PROVIDER_SHA;launcher.MANIFEST_SHA=PROVIDER_MANIFEST
 def done(log):return bool(re.search(re.escape(EXIT)+r"\d+\)",log))
 result=launcher.run_guest(a.package,rpx,out,a.mode,900,done)
 log=result.pop("log");proof=classify_guest(log,pin["title"],a.mode,oracle,launcher,expected,(out/"host-console.log").read_text(errors="replace"))
 proof.update(result)
 proof["host_verified"]=result["host_process_rc"]==0 and result["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (result["harness_reason"]=="GUEST_TERMINAL" or not result["host_stopped_by_harness"])
 proof.update(mode=a.mode,source=pin["source"],rpx_sha256=pin["hashes"][rpx.name],expected_title=pin["title"],provider_run=PROVIDER_RUN,
   physical_verified=False,renderer_verified=False)
 proof["ok"]=proof["ok"] and proof["marker_count"]==40 and proof["host_verified"] and proof["cemu_sha256"]==PROVIDER_SHA and proof["manifest_sha256"]==PROVIDER_MANIFEST
 (out/"summary.json").write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2));return proof["ok"]
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--install-only",action="store_true");p.add_argument("--mode",choices=("jit","interp"))
 p.add_argument("--package",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
 for arg in ("artifact","pin","deps-proof"):p.add_argument("--"+arg,type=Path)
 raise SystemExit(0 if run(p.parse_args()) else 1)
if __name__=="__main__":main()
