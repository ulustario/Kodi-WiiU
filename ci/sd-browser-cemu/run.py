#!/usr/bin/env python3
"""Diagnostica elenco SD e selezione originale, RPX/fixture/provider immutabili."""
import argparse,hashlib,importlib.util,json,re,shutil,sys,tempfile
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={
 CI/"cemu-verified-runtime/launcher.py":"377ce16919dbc5c7e5fe3faf7d8e4f359574fc42",
 CI/"cemu-verified-runtime/install_runtime_deps.py":"53fa2b4b3073351c397386861260ee73faba5a2b",
 CI/"cemu-combined-vfs-truncate/verify_combined_package.py":"de53501da6fd0ea1313b0daa109345893040007c",
 CI.parent/"kodi-sd-browser-gate/tests/oracle.py":"91c6f3d7850d600e5c597e4fd113c3be1db051da",
}
PROVIDER_RUN=53149278761
PROVIDER_SHA="4042a7ca23fa8a604981875b8ddb67e847dfb06814f82b67020418eb86b84973"
PROVIDER_MANIFEST="f6a3ed77182dd6f9ea8c5d1420742b27aac9647616efb2e1843fa4100724ca5c"
EXIT="The title terminated the process by calling coreinit.exit("
FIXTURES={"sample.mp4":(10061,"6c0b60742cb199f82d435c61f5524b6c3e76b6d4e0d082ddb687ddcd4cd2dbbb"),
 "tiny.mp4":(4,"8950abfda7b727630760dd35bcf5c3daa7631aff223a90f7728c0d2521dde10c"),
 "malformed.mp4":(64,"be4d3ed1fc5f5cfa00735b28605a975f3293fa235d23abb1d9dea380fba0fb87"),
 "oversize.mp4":(16777217,"1003b1b5dc078189799a1216ce0f9fbcebb94e8b6b83c58c4b03345f07f94ced")}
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
def content_verify(directory,manifest):
 expected={}
 for line in manifest.read_text().splitlines():
  digest,name=line.split(None,1);p=Path(name.strip())
  if not re.fullmatch(r"[0-9a-f]{64}",digest) or not p.parts or p.parts[0]!="content" or p.is_absolute() or ".." in p.parts or p in expected or p.suffix.lower()==".mp4":
   raise ValueError("Manifesto content non valido")
  expected[p]=digest
 all_paths=list((directory/"content").rglob("*"))
 if any(p.is_symlink() for p in all_paths):raise ValueError("Link simbolico content")
 actual={p.relative_to(directory) for p in all_paths if p.is_file()}
 if actual!=set(expected):raise ValueError("Inventario content non corrispondente")
 for p,d in expected.items():
  if sha(directory/p)!=d:raise ValueError("Content hash mismatch "+str(p))
def verify_sd_fixtures(artifact):
 root=artifact/"sd-fixtures"
 if root.is_symlink() or {p.name for p in root.iterdir()}!=set(FIXTURES):raise ValueError("Set fixture SD non corrispondente")
 for name,(size,digest) in FIXTURES.items():
  path=root/name
  if path.is_symlink() or not path.is_file() or path.stat().st_size!=size or sha(path)!=digest:raise ValueError("Fixture SD non corrispondente "+name)
def verify_artifact(artifact,pin):
 for name,digest in pin["hashes"].items():
  p=artifact/name
  if not p.is_file() or p.is_symlink() or sha(p)!=digest:raise ValueError("Artifact mismatch "+name)
 rpx=artifact/"kodi-wiiu-sd-browser-selftest.rpx";raw=rpx.read_bytes()
 if len(raw)!=pin["rpx_size"] or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or title_id(raw)!=pin["title"]:raise ValueError("RPX format/title mismatch")
 if (artifact/"source-commit.txt").read_text().splitlines()!=[pin["source"]]:raise ValueError("Source mismatch")
 if (artifact/"sd/storage-profile.txt").read_text().splitlines()!=["OFF"]:raise ValueError("Profilo storage inatteso")
 content_verify(artifact,artifact/"content.sha256")
 verify_sd_fixtures(artifact)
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
 if not proof.get("extra_runtime_packages",{}).get("imagemagick",{}).get("version"):raise ValueError("Screenshot runtime non documentato")
def unsupported_sd(log):
 return [x for x in log.splitlines() if any(a in x.lower() for a in ("fsunmount","fsaunmount","fsmount","fsgetmountsource","fsopendir","fsreaddir","fsclosedir","fsaddclient","fsdelclient")) and any(y in x.lower() for y in ("unsupported","unimplemented","unknown","missing"))]
def classify_guest(log,title,mode,oracle,launcher,host_console=""):
 rows=log.splitlines();raw=[];terminal=[];exits=[];titles=[]
 for i,line in enumerate(rows):
  if EXIT in line:exits.append((i,line))
  if "Generated placeholder TitleId: " in line:titles.append((i,line))
  if "[OSConsole] " not in line:continue
  value=line.split("[OSConsole] ",1)[1].strip()
  raw.append(value)
  if value==oracle.expected(False)[-1]:terminal.append(i)
 app=[x for x in raw if x.startswith(oracle.P)]
 app_valid=oracle.classify("\n".join(raw))
 exit_valid=len(exits)==1 and len(terminal)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith("coreinit.exit(0)")
 title_valid=len(titles)==1 and titles[0][1].endswith(title) and bool(terminal) and titles[0][0]<terminal[0]
 mode_valid=launcher.mode_verified(log,mode,lambda line:oracle.P+"BOUNDS " in line)
 trap_valid=not any(marker in log+"\n"+host_console for marker in ("CEMU_PPC_TRAP_TAKEN","KODI_SHADER_GL_ERROR","KODI_GL_ERROR","Segmentation fault","Error: signal "))
 unsupported=unsupported_sd(log)+unsupported_sd(host_console)
 return dict(ok=app_valid and exit_valid and title_valid and mode_valid and trap_valid and not unsupported,
   app_verified=app_valid,guest_exit_verified=exit_valid,title_verified=title_valid,mode_verified=mode_valid,
   traps_and_gl_errors_absent=trap_valid,sd_unsupported=unsupported,markers=app)
def selftest(oracle,launcher):
 oracle.selftest();title="ffffffff12345678"
 for mode in ("jit","interp"):
  cpu=launcher.cpu_probe.DISABLED if mode=="interp" else launcher.cpu_probe.INITIALIZED
  lines=["Generated placeholder TitleId: "+title,cpu]+["[OSConsole] "+x for x in oracle.expected(False)]+[EXIT+"0)"]
  log="\n".join(lines)
  assert classify_guest(log,title,mode,oracle,launcher)["ok"]
  for i in range(len(lines)):
   assert not classify_guest("\n".join(lines[:i]+lines[i+1:]),title,mode,oracle,launcher)["ok"]
  assert not classify_guest(log.replace(EXIT+"0)",EXIT+"1)"),title,mode,oracle,launcher)["ok"]
  assert not classify_guest(log+"\nCEMU_PPC_TRAP_TAKEN",title,mode,oracle,launcher)["ok"]
  assert not classify_guest(log,title,"jit" if mode=="interp" else "interp",oracle,launcher)["ok"]
  assert not classify_guest(log+"\nUnsupported lib call: coreinit.FSUnmount",title,mode,oracle,launcher)["ok"]
  assert not classify_guest(log,title,mode,oracle,launcher,"Unsupported lib call: coreinit.FSAUnmount")["ok"]
 print("KODI_SD_BROWSER_CEMU_CLASSIFIER_SELFTEST_PASS")
def run(a):
 validate_pins();verify_provider(a.package)
 sys.path.insert(0,str(CI/"cemu-verified-runtime"))
 import launcher,install_runtime_deps as deps
 if a.install_only:
  deps.CEMU_SHA=PROVIDER_SHA;deps.MANIFEST_SHA=PROVIDER_MANIFEST
  # Screenshot richiesti: stesso installer, aggiunge il pacchetto runtime e ne registra la versione.
  deps.TOOLS=(*deps.TOOLS,"imagemagick")
  sys.argv=[str(CI/"cemu-verified-runtime/install_runtime_deps.py"),"--package",str(a.package),"--output",str(a.output)]
  deps.main();return True
 spec=importlib.util.spec_from_file_location("sd_browser_oracle",CI.parent/"kodi-sd-browser-gate/tests/oracle.py")
 oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
 selftest(oracle,launcher)
 if not all((a.mode,a.artifact,a.pin,a.deps_proof)):raise ValueError("Input immutabili richiesti")
 verify_deps(json.loads(a.deps_proof.read_text()),deps)
 pin=json.loads(a.pin.read_text())
 rpx=verify_artifact(a.artifact,pin);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 launcher.verify_patched_package=verify_provider
 launcher.CEMU_SHA=PROVIDER_SHA;launcher.MANIFEST_SHA=PROVIDER_MANIFEST
 captured=set()
 def observe(log,env):
  for key,marker in (("menu",oracle.P+"MENU original="),("video",oracle.P+"FRAME index=0"),("restored",oracle.P+"MENU_RESTORED")):
   if marker in log and key not in captured:
    captured.add(key);launcher.cpu_probe.gate.capture(out/("screen-"+key+".png"),env)
 def done(log):return bool(re.search(re.escape(EXIT)+r"\d+\)",log))
 with tempfile.TemporaryDirectory(prefix="kodi-sd-app-content-") as tmp:
  root=Path(tmp);target=root/"code"/rpx.name;target.parent.mkdir()
  shutil.copyfile(rpx,target);shutil.copytree(a.artifact/"content",root/"content")
  if sha(target)!=pin["hashes"][rpx.name]:raise ValueError("Copy RPX mismatch")
  content_verify(root,a.artifact/"content.sha256")
  result=launcher.run_guest(a.package,target,out,a.mode,900,done,on_poll=observe,capture=True,sd_content=a.artifact/"sd-fixtures")
 log=result.pop("log");proof=classify_guest(log,pin["title"],a.mode,oracle,launcher,(out/"host-console.log").read_text(errors="replace"))
 proof.update(result)
 proof["host_verified"]=result["host_process_rc"]==0 and result["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (result["harness_reason"]=="GUEST_TERMINAL" or not result["host_stopped_by_harness"])
 proof["sd_fixture_verified"]=json.loads((out/"sd-fixture-proof.json").read_text())=={n:{"bytes":size,"sha256":digest} for n,(size,digest) in FIXTURES.items()}
 proof.update(mode=a.mode,source=pin["source"],rpx_sha256=pin["hashes"][rpx.name],expected_title=pin["title"],provider_run=PROVIDER_RUN,
   physical_display_verified=False,physical_touch_verified=False,physical_sd_verified=False,general_browser_verified=False,rendered_names_verified=False)
 proof["ok"]=proof["ok"] and proof["host_verified"] and proof["sd_fixture_verified"] and proof["cemu_sha256"]==PROVIDER_SHA and proof["manifest_sha256"]==PROVIDER_MANIFEST
 (out/"summary.json").write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2));return proof["ok"]
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--install-only",action="store_true");p.add_argument("--mode",choices=("jit","interp"))
 p.add_argument("--package",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
 for arg in ("artifact","pin","deps-proof"):p.add_argument("--"+arg,type=Path)
 raise SystemExit(0 if run(p.parse_args()) else 1)
if __name__=="__main__":main()
