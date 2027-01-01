#!/usr/bin/env python3
"""Prova il RPX originale immutato con il provider sperimentale immutabile gia compilato."""
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,tempfile
from pathlib import Path
from verify_views_package import verify
import os
ORACLE_COMMIT="9a4c30e609e53c287b1bb050833451e190ea5210"
def blob(path):
 data=path.read_bytes()
 return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def load_gate(root):
 root=root.resolve()
 if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=ORACLE_COMMIT:
  raise ValueError("Checkout oracoli storico non corrispondente")
 app=root/"ci/local-app-cemu"
 for name,want in {"gate.py":"5be61b3a965db3b7b06299d39602c309b2a2b21c",
  "pin.json":"af92668dce71893623b7eb0e51bf2e3ce5424b11"}.items():
  if blob(app/name)!=want:raise ValueError("Gate nativo originale modificato: "+name)
 spec=importlib.util.spec_from_file_location("local_app_original_gate",app/"gate.py")
 gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
 return gate,app
def trace_check(log):
 # Ogni marker pixel deriva da una lettura reale: 3 menu x6 + 10 frame.
 guard=re.compile(r"CEMU_LINEAR_STAGING_GUARD match=1 src_flags=(0|3) dst_flags=0 src_pitch=(\d+) dst_pitch=(\d+) src_tile=1 dst_tile=16$")
 copy=re.compile(r"CEMU_LINEAR_STAGING_COPY width=854 height=480 src_flags=(0|3) dst_flags=0 src_pitch=(\d+) dst_pitch=(\d+) src_tile=1 dst_tile=0$")
 count=0;pending=None;phases=[]
 for line in log.splitlines():
  if "CEMU_LINEAR_STAGING_GUARD" in line:
   m=guard.search(line)
   if not m:
    if "match=0 " in line and pending is None:continue
    return False
   if pending is not None or int(m[2])<854 or int(m[3])<854:return False
   pending=(int(m[1]),int(m[2]),int(m[3]))
  elif "CEMU_LINEAR_STAGING_COPY" in line:
   m=copy.search(line)
   if not m or pending!=(int(m[1]),int(m[2]),int(m[3])):return False
   pending=None;count+=1
  elif "[OSConsole] KODI_LOCAL_APP_MENU_PIXELS " in line:
   phases.append(count);count=0
  elif "[OSConsole] KODI_LOCAL_APP_VIDEO_PIXELS " in line:
   phases.append(count);count=0
 return pending is None and count==0 and phases==[6]+[1]*8+[6]+[1]*2+[6]
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--self-test",action="store_true")
 p.add_argument("--mode",choices=("jit","interp"))
 p.add_argument("--oracle-root",type=Path,required=True);p.add_argument("--binary-sha");p.add_argument("--manifest-sha");p.add_argument("--provider-run")
 for arg in ("package","artifact","output","native-run","native-artifacts"):p.add_argument("--"+arg,type=Path)
 a=p.parse_args()
 gate,app=load_gate(a.oracle_root)
 if a.self_test:
  gate.selftest()
  g="CEMU_LINEAR_STAGING_GUARD match=1 src_flags=0 dst_flags=0 src_pitch=896 dst_pitch=854 src_tile=1 dst_tile=16"
  c="CEMU_LINEAR_STAGING_COPY width=854 height=480 src_flags=0 dst_flags=0 src_pitch=896 dst_pitch=854 src_tile=1 dst_tile=0"
  rows=[]
  for n in [6]+[1]*8+[6]+[1]*2+[6]:
   rows.extend([g,c]*n);rows.append("[OSConsole] KODI_LOCAL_APP_"+("MENU_PIXELS " if n==6 else "VIDEO_PIXELS "))
  assert trace_check("\n".join(rows))
  assert not trace_check("\n".join(rows[1:]))
  assert not trace_check("\n".join(rows).replace("src_flags=0","src_flags=3",1))
  assert trace_check("\n".join(rows).replace("src_flags=0","src_flags=3",2))
  assert not trace_check("\n".join(rows).replace("src_flags=0","src_flags=1",2))
  assert not trace_check("\n".join(rows).replace("src_pitch=896 dst_pitch=854 src_tile=1 dst_tile=0","src_pitch=864 dst_pitch=854 src_tile=1 dst_tile=0",1))
  print("CEMU_LINEAR_STAGING_TRACE_CLASSIFIER_PASS 28 real-copy pairs required")
  return 0
 if not all((a.mode,a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.binary_sha,a.manifest_sha,a.provider_run)):p.error("input immutabili richiesti")
 pin=json.loads((app/"pin.json").read_text())
 gate.verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),pin["run"],pin["source"],pin["artifact"],"wiiu-local-app",pin["zip_sha"])
 if not re.fullmatch(r"[0-9]+",a.provider_run) or os.environ.get("GITHUB_RUN_ID")!=a.provider_run:raise ValueError("Provider non appartiene alla stessa campagna")
 expected=verify(a.package)
 if expected!=(a.binary_sha,a.manifest_sha):raise ValueError("Provider diverso dagli output immutabili del build")
 if expected!=(gate.sha(a.package/"Cemu"),gate.sha(a.package/"SHA256SUMS")):raise ValueError("Digest provider sperimentale incoerente")
 def locked_verify(package):
  actual=verify(package)
  if actual!=expected:raise ValueError("Provider sperimentale cambiato durante test")
  return actual
 gate.launcher.verify_patched_package=locked_verify
 rpx=gate.verify_artifact(a.artifact,pin);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 captured=set()
 def observe(log,env):
  for key,marker in (("menu",gate.oracle.P+"MENU original="),("video",gate.oracle.P+"FRAME index=0"),("restored",gate.oracle.P+"MENU_RESTORED")):
   if marker in log and key not in captured:
    captured.add(key);gate.launcher.cpu_probe.gate.capture(out/("screen-"+key+".png"),env)
 def done(log):
  return bool(re.search(re.escape(gate.EXIT)+r"\d+\)",log))
 with tempfile.TemporaryDirectory(prefix="kodi-local-app-readback-") as tmp:
  root=Path(tmp);target=root/"code"/rpx.name;target.parent.mkdir()
  shutil.copyfile(rpx,target);shutil.copytree(a.artifact/"content",root/"content")
  if gate.sha(target)!=pin["hashes"][rpx.name]:raise ValueError("Copy RPX mismatch")
  gate.content_verify(root,a.artifact/"content.sha256")
  result=gate.launcher.run_guest(a.package,target,out,a.mode,900,done,on_poll=observe,capture=True)
 log=result.pop("log");proof=gate.classify_guest(log,pin["title"],a.mode)
 proof.update(result)
 proof["host_verified"]=result["host_process_rc"]==0 and result["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (result["harness_reason"]=="GUEST_TERMINAL" or not result["host_stopped_by_harness"])
 proof.update(mode=a.mode,source=pin["source"],rpx_sha256=pin["hashes"][rpx.name],expected_title=pin["title"],provider_profile="linear-readback-experimental",provider_run=a.provider_run,oracle_commit=ORACLE_COMMIT)
 proof["real_staging_copy_verified"]=trace_check(log)
 proof["ok"]=proof["ok"] and proof["real_staging_copy_verified"] and proof["host_verified"] and (proof["cemu_sha256"],proof["manifest_sha256"])==expected and locked_verify(a.package)==expected
 (out/"summary.json").write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
 return 0 if proof["ok"] else 1
if __name__=="__main__":raise SystemExit(main())
