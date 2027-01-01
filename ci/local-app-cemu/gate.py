#!/usr/bin/env python3
"""Verifica il RPX integrato immutabile con provider combinato già verificato."""
import argparse,hashlib,importlib.util,json,re,shutil,sys,tempfile
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
PINS={CI/"cemu-verified-runtime/launcher.py":"eaade503baaf3d990787906730cbd9106c9706a8",
 CI/"cemu-clear-experiment/verify_clear_package.py":"c559ef2ec7b7a121d2d4f62776d061d6e0c035d3",
 CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
 CI.parent/"kodi-local-app-gate/tests/oracle.py":"84842addd39322cf803db62fef8b3a0489a2585e"}
for path,want in PINS.items():
 raw=path.read_bytes()
 if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=want:raise ValueError("Oracolo/provider modificato "+str(path))
spec=importlib.util.spec_from_file_location("app_oracle",CI.parent/"kodi-local-app-gate/tests/oracle.py")
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
sys.path.insert(0,str(CI/"cemu-clear-experiment"))
from verify_clear_package import verify
sys.path.insert(0,str(CI/"cemu-verified-runtime"))
import launcher
from install_runtime_deps import SONAMES,INDEX_SHA
PROVIDER_RUN=52979250536
PROVIDER_COMMIT="1d4e77e0c2fce7e39111dbded82a91b2132affd1"
PROVIDER_ARTIFACT=18336475570
PROVIDER_ZIP="8f5df539a867596c1d0a0457667005d6fa9f0655864f918f51c84d5ea684a84c"
PROVIDER_SHA="ba04dc70cc6ffc3615020e291a960bdf4a4562267f9ade602cb6e87094dc77ea"
PROVIDER_MANIFEST="ca9f09983d900dd10e0ca4dbfb882d625e29fa3a540ada40ff33ca987e404f40"
EXIT="The title terminated the process by calling coreinit.exit("
BRIDGE=["KODI_WIIU_PICTURE_DECODE hw=0 sent=8 before=8 after=8 timebase=1000000","KODI_PICTURE_TRACE cleanup_done hw=0 rc=0"]
def verify_run(run,artifacts,run_id,source,artifact_id,name,zip_sha):
 if (run.get("id"),run.get("head_sha"),run.get("conclusion"))!=(run_id,source,"success"):raise ValueError("Run non corrispondente")
 entries=[a for a in artifacts.get("artifacts",[]) if a.get("id")==artifact_id]
 if len(entries)!=1:raise ValueError("Artefatto non univoco")
 a=entries[0]
 if (a.get("name"),a.get("digest"),a.get("expired"))!=(name,"sha256:"+zip_sha,False):raise ValueError("Artefatto non corrispondente")
 if (a.get("workflow_run") or {}).get("id")!=run_id or (a.get("workflow_run") or {}).get("head_sha")!=source:raise ValueError("Provenienza incoerente")
def verify_combined(package):
 actual=verify(package)
 if actual!=(PROVIDER_SHA,PROVIDER_MANIFEST):raise ValueError("Provider combinato non corrispondente")
 return actual
def verify_deps(proof):
 if (proof.get("runtime_only"),proof.get("provider_binary_sha256"),proof.get("provider_manifest_sha256"),proof.get("ubuntu_contents_index_sha256"))!=(True,PROVIDER_SHA,PROVIDER_MANIFEST,INDEX_SHA):raise ValueError("Runtime proof mismatch")
 rows=proof.get("actual_direct_sonames",{})
 if set(rows)!=set(SONAMES):raise ValueError("SONAME inattesi")
 for name,p in rows.items():
  if p.get("package")!=SONAMES[name] or p.get("architecture")!="amd64" or not p.get("version") or not p.get("loaded_path"):raise ValueError("Runtime package mismatch "+name)
 extra=proof.get("extra_runtime_packages",{}).get("imagemagick",{})
 if not extra.get("version"):raise ValueError("Screenshot runtime non documentato")
def title_id(data):
 # Cemu v2.6 CafeSystem.cpp generateHashFromRawRPXData, rotl32(3)+byte.
 h=0x3416dcbf
 for v in data:h=(((h<<3)|(h>>29))+v)&0xffffffff
 return f"ffffffff{h:08x}"
def content_verify(directory,manifest):
 expected={}
 for line in manifest.read_text().splitlines():
  digest,name=line.split(None,1);p=Path(name.strip())
  if not p.parts or p.parts[0]!="content" or p.is_absolute() or ".." in p.parts or p in expected:raise ValueError("Content manifest path")
  expected[p]=digest
 actual={p.relative_to(directory) for p in (directory/"content").rglob("*") if p.is_file()}
 if actual!=set(expected):raise ValueError("Content inventory mismatch")
 for p,d in expected.items():
  if (directory/p).is_symlink() or sha(directory/p)!=d:raise ValueError("Content hash mismatch "+str(p))
def verify_artifact(artifact,pin):
 for name,digest in pin["hashes"].items():
  p=artifact/name
  if not p.is_file() or p.is_symlink() or sha(p)!=digest:raise ValueError("Artifact mismatch "+name)
 rpx=artifact/"kodi-wiiu-app-selftest.rpx";raw=rpx.read_bytes()
 if len(raw)!=pin["rpx_size"] or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or title_id(raw)!=pin["title"]:raise ValueError("RPX format/title mismatch")
 if (artifact/"source-commit.txt").read_text().splitlines()!=[pin["source"]]:raise ValueError("Source mismatch")
 content_verify(artifact,artifact/"content.sha256")
 return rpx
def classify_guest(log,title,mode):
 rows=log.splitlines();raw=[];terminal=[];exits=[];titles=[]
 for i,line in enumerate(rows):
  if EXIT in line:exits.append((i,line))
  if "Generated placeholder TitleId: " in line:titles.append((i,line))
  if "[OSConsole] " not in line:continue
  value=line.split("[OSConsole] ",1)[1].strip()
  raw.append(value)
  if value==oracle.expected()[-1]:terminal.append(i)
 app=[x for x in raw if x.startswith(oracle.P)]
 order=[];bridge_valid=True
 for x in raw:
  if x.startswith(oracle.P) or x.startswith("KODI_WIIU_PICTURE_DECODE") or x.startswith("KODI_PICTURE_TRACE cleanup_done"):order.append(x)
 expected_order=[]
 for x in app:
  if x.startswith(oracle.P+"PLAYBACK_PASS"):expected_order.extend(BRIDGE)
  expected_order.append(x)
 bridge_valid=order==expected_order
 app_valid=oracle.classify("\n".join(raw))
 exit_valid=len(exits)==1 and len(terminal)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith("coreinit.exit(0)")
 title_valid=len(titles)==1 and titles[0][1].endswith(title) and bool(terminal) and titles[0][0]<terminal[0]
 mode_valid=launcher.mode_verified(log,mode,lambda line:oracle.P+"SETTINGS " in line)
 trap_valid="CEMU_PPC_TRAP_TAKEN" not in log and "KODI_SHADER_GL_ERROR" not in log and "KODI_GL_ERROR" not in log
 return dict(ok=app_valid and bridge_valid and exit_valid and title_valid and mode_valid and trap_valid,
  app_verified=app_valid,bridge_verified=bridge_valid,guest_exit_verified=exit_valid,title_verified=title_valid,mode_verified=mode_valid,
  traps_and_gl_errors_absent=trap_valid,markers=app)
def selftest():
 oracle.selftest();title="ffffffff12345678"
 for mode in ("jit","interp"):
  cpu=launcher.cpu_probe.DISABLED if mode=="interp" else launcher.cpu_probe.INITIALIZED
  lines=["Generated placeholder TitleId: "+title,cpu]
  for x in oracle.expected():
   if x.startswith(oracle.P+"PLAYBACK_PASS"):lines.extend("[OSConsole] "+y for y in BRIDGE)
   lines.append("[OSConsole] "+x)
  lines.append(EXIT+"0)")
  log="\n".join(lines)
  assert classify_guest(log,title,mode)["ok"]
  for i in range(len(lines)):
   assert not classify_guest("\n".join(lines[:i]+lines[i+1:]),title,mode)["ok"]
  assert not classify_guest(log.replace(EXIT+"0)",EXIT+"1)"),title,mode)["ok"]
  assert not classify_guest(log+"\nCEMU_PPC_TRAP_TAKEN",title,mode)["ok"]
  assert not classify_guest(log,title,"jit" if mode=="interp" else "interp")["ok"]
 print("KODI_LOCAL_APP_CEMU_CLASSIFIER_SELFTEST_PASS")
def run(a):
 pin=json.loads(a.pin.read_text())
 verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),pin["run"],pin["source"],pin["artifact"],"wiiu-local-app",pin["zip_sha"])
 verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_COMMIT,PROVIDER_ARTIFACT,"cemu-trap-clear-experiment-package",PROVIDER_ZIP)
 verify_deps(json.loads(a.deps_proof.read_text()));verify_combined(a.package)
 launcher.verify_patched_package=verify_combined
 rpx=verify_artifact(a.artifact,pin);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 captured=set()
 def observe(log,env):
  for key,marker in (("menu",oracle.P+"MENU original="),("video",oracle.P+"FRAME index=0"),("restored",oracle.P+"MENU_RESTORED")):
   if marker in log and key not in captured:
    captured.add(key);launcher.cpu_probe.gate.capture(out/("screen-"+key+".png"),env)
 def done(log):
  # Attende l'uscita guest effettiva, non un semplice marker.
  return bool(re.search(re.escape(EXIT)+r"\d+\)",log))
 with tempfile.TemporaryDirectory(prefix="kodi-local-app-content-") as tmp:
  root=Path(tmp);target=root/"code"/rpx.name;target.parent.mkdir()
  shutil.copyfile(rpx,target);shutil.copytree(a.artifact/"content",root/"content")
  if sha(target)!=pin["hashes"][rpx.name]:raise ValueError("Copy RPX mismatch")
  content_verify(root,a.artifact/"content.sha256")
  result=launcher.run_guest(a.package,target,out,a.mode,900,done,on_poll=observe,capture=True)
 log=result.pop("log");proof=classify_guest(log,pin["title"],a.mode)
 proof.update(result)
 proof["host_verified"]=result["host_process_rc"]==0 and result["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (result["harness_reason"]=="GUEST_TERMINAL" or not result["host_stopped_by_harness"])
 proof.update(mode=a.mode,source=pin["source"],rpx_sha256=pin["hashes"][rpx.name],expected_title=pin["title"])
 proof["ok"]=proof["ok"] and proof["host_verified"] and proof["cemu_sha256"]==PROVIDER_SHA and proof["manifest_sha256"]==PROVIDER_MANIFEST
 (out/"summary.json").write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2));return proof["ok"]
def main():
 p=argparse.ArgumentParser();p.add_argument("--self-test",action="store_true");p.add_argument("--mode",choices=("jit","interp"))
 for arg in ("package","artifact","output","pin","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):p.add_argument("--"+arg,type=Path)
 a=p.parse_args()
 if a.self_test:selftest();return
 if not all((a.mode,a.package,a.artifact,a.output,a.pin,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof)):p.error("input immutabili richiesti")
 raise SystemExit(0 if run(a) else 1)
if __name__=="__main__":main()
