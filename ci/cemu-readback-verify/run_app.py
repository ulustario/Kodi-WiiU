#!/usr/bin/env python3
"""Prova il RPX originale immutato con il provider sperimentale immutabile gia compilato."""
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,tempfile
from pathlib import Path
from verify_external import verify_external
ORACLE_COMMIT="9a4c30e609e53c287b1bb050833451e190ea5210"
PROVIDER_RUN=53140452124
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
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--self-test",action="store_true")
 p.add_argument("--mode",choices=("jit","interp"))
 p.add_argument("--oracle-root",type=Path,required=True);p.add_argument("--provider-proof",type=Path)
 for arg in ("package","artifact","output","native-run","native-artifacts"):p.add_argument("--"+arg,type=Path)
 a=p.parse_args()
 gate,app=load_gate(a.oracle_root)
 if a.self_test:gate.selftest();return 0
 if not all((a.mode,a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_proof)):p.error("input immutabili richiesti")
 pin=json.loads((app/"pin.json").read_text())
 gate.verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),pin["run"],pin["source"],pin["artifact"],"wiiu-local-app",pin["zip_sha"])
 expected=verify_external(a.package,a.provider_proof)
 if expected!=(gate.sha(a.package/"Cemu"),gate.sha(a.package/"SHA256SUMS")):raise ValueError("Digest provider sperimentale incoerente")
 def locked_verify(package):
  actual=verify_external(package,a.provider_proof)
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
 proof.update(mode=a.mode,source=pin["source"],rpx_sha256=pin["hashes"][rpx.name],expected_title=pin["title"],provider_profile="linear-readback-experimental",provider_run=PROVIDER_RUN,oracle_commit=ORACLE_COMMIT)
 proof["ok"]=proof["ok"] and proof["host_verified"] and (proof["cemu_sha256"],proof["manifest_sha256"])==expected and locked_verify(a.package)==expected
 (out/"summary.json").write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
 return 0 if proof["ok"] else 1
if __name__=="__main__":raise SystemExit(main())
