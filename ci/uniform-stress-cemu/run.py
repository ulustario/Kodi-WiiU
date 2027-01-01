#!/usr/bin/env python3
"""Sonda isolata uniform shadow, provider combinato immutabile."""
import argparse,hashlib,importlib.util,json,re,shutil,sys,tempfile
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={
 CI/"cemu-verified-runtime/launcher.py":"377ce16919dbc5c7e5fe3faf7d8e4f359574fc42",
 CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
 CI/"cemu-combined-sd-views/verify_combined_package.py":"b4914ee1194d247409cb5167a659bdad4fdee916",
 CI.parent/"kodi-uniform-stress-gate/oracle.py":"33aeab5df66f5033eef96040506c6703cd94f8d6",
}
PROVIDER_RUN=53145239211
PROVIDER_SHA="6972caa8ed0e9d581570d3af7d701a3b9014a28ca96c92eac9f49018ef2be39c"
PROVIDER_MANIFEST="a31512e8df786afdf4101cdfe655bdc50be73ae14e3086010b43b9d10186c863"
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
 rpx=artifact/"kodi-uniform-stress.rpx";raw=rpx.read_bytes()
 if len(raw)!=pin["rpx_size"] or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or title_id(raw)!=pin["title"]:raise ValueError("RPX format/title mismatch")
 if (artifact/"source-commit.txt").read_text().splitlines()!=[pin["source"]]:raise ValueError("Source mismatch")
 return rpx
def verify_provider(package):
 sys.path.insert(0,str(CI/"cemu-combined-sd-views"))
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
def classify_guest(log,title,mode,oracle,launcher,host_console=""):
 rows=log.splitlines()
 titles=[(i,x) for i,x in enumerate(rows) if "Generated placeholder TitleId: " in x]
 terminal=[i for i,x in enumerate(rows) if "[OSConsole] "+oracle.P+"PASS rc=0" in x]
 markers=[x.split("[OSConsole] ",1)[1].strip() for x in rows if "[OSConsole] "+oracle.P in x]
 oracle_valid=oracle.classify(log)
 title_valid=len(titles)==1 and titles[0][1].endswith(title) and bool(terminal) and titles[0][0]<terminal[0]
 mode_valid=launcher.mode_verified(log,mode,lambda line:oracle.P+"SET stage=repeat seq=0 " in line)
 trap_valid=not any(marker in log+"\n"+host_console for marker in ("CEMU_PPC_TRAP_TAKEN","KODI_SHADER_GL_ERROR","KODI_GL_ERROR","Segmentation fault","Error: signal "))
 return dict(ok=oracle_valid and title_valid and mode_valid and trap_valid,oracle_verified=oracle_valid,
 title_verified=title_valid,mode_verified=mode_valid,traps_and_gl_errors_absent=trap_valid,marker_count=len(markers),
 last_markers=markers[-20:])
def selftest(oracle,launcher):
 oracle.selftest();title="ffffffff12345678"
 for mode in ("jit","interp"):
  cpu=launcher.cpu_probe.DISABLED if mode=="interp" else launcher.cpu_probe.INITIALIZED
  lines=["Generated placeholder TitleId: "+title,cpu]+["[OSConsole] "+x for x in oracle.model(1,2,[4,5,6],[4,5,6])]+[EXIT+"0)"]
  log="\n".join(lines)
  assert classify_guest(log,title,mode,oracle,launcher)["ok"]
  for i in (0,1,len(lines)-1):
   assert not classify_guest("\n".join(lines[:i]+lines[i+1:]),title,mode,oracle,launcher)["ok"]
  assert not classify_guest(log,title,"jit" if mode=="interp" else "interp",oracle,launcher)["ok"]
  assert not classify_guest(log,title,mode,oracle,launcher,"Error: signal 11")["ok"]
 print("KODI_UNIFORM_STRESS_CEMU_CLASSIFIER_SELFTEST_PASS")
def run(a):
 validate_pins();verify_provider(a.package)
 sys.path.insert(0,str(CI/"cemu-verified-runtime"))
 import launcher,install_runtime_deps as deps
 if a.install_only:
  deps.CEMU_SHA=PROVIDER_SHA;deps.MANIFEST_SHA=PROVIDER_MANIFEST
  sys.argv=[str(CI/"cemu-verified-runtime/install_runtime_deps.py"),"--package",str(a.package),"--output",str(a.output)]
  deps.main();return True
 spec=importlib.util.spec_from_file_location("uniform_stress_oracle",CI.parent/"kodi-uniform-stress-gate/oracle.py")
 oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
 selftest(oracle,launcher)
 if not all((a.mode,a.artifact,a.pin,a.deps_proof)):raise ValueError("Input immutabili richiesti")
 verify_deps(json.loads(a.deps_proof.read_text()),deps)
 pin=json.loads(a.pin.read_text())
 rpx=verify_artifact(a.artifact,pin);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 launcher.verify_patched_package=verify_provider
 launcher.CEMU_SHA=PROVIDER_SHA;launcher.MANIFEST_SHA=PROVIDER_MANIFEST
 def done(log):return bool(re.search(re.escape(EXIT)+r"\d+\)",log))
 result=launcher.run_guest(a.package,rpx,out,a.mode,900,done)
 log=result.pop("log");proof=classify_guest(log,pin["title"],a.mode,oracle,launcher,(out/"host-console.log").read_text(errors="replace"))
 proof.update(result)
 proof["host_verified"]=result["host_process_rc"]==0 and result["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (result["harness_reason"]=="GUEST_TERMINAL" or not result["host_stopped_by_harness"])
 proof.update(mode=a.mode,source=pin["source"],rpx_sha256=pin["hashes"][rpx.name],expected_title=pin["title"],provider_run=PROVIDER_RUN,
   physical_verified=False,app_playback_verified=False)
 proof["ok"]=proof["ok"] and proof["host_verified"] and proof["cemu_sha256"]==PROVIDER_SHA and proof["manifest_sha256"]==PROVIDER_MANIFEST
 (out/"summary.json").write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2));return proof["ok"]
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--install-only",action="store_true");p.add_argument("--mode",choices=("jit","interp"))
 p.add_argument("--package",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
 for arg in ("artifact","pin","deps-proof"):p.add_argument("--"+arg,type=Path)
 raise SystemExit(0 if run(p.parse_args()) else 1)
if __name__=="__main__":main()
