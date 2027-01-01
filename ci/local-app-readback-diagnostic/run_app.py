#!/usr/bin/env python3
"""Prova il RPX originale immutato con il provider sperimentale immutabile gia compilato."""
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,sys,tempfile
from pathlib import Path
ORACLE_COMMIT="9a4c30e609e53c287b1bb050833451e190ea5210"
PROVIDER_RUN=53140452124
def blob(path):
 data=path.read_bytes()
 return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
CI=Path(__file__).resolve().parents[1]
for path,want in ((CI/"cemu-readback-verify/verify_external.py","55b7032ff824a315f975cfb821ba7e64e62638aa"),
                  (CI/"cemu-readback-experiment/verify_readback_package.py","09923c741f5b510d04c63d70a1a5e36220f5bf87"),
                  (Path(__file__).resolve().parent/"pin.json","1977f86a3dcbd73371b9036423da4574b20688d6")):
 if blob(path)!=want:raise ValueError("Pin diagnostico modificato: "+str(path))
sys.path.insert(0,str(CI/"cemu-readback-verify"))
from verify_external import verify_external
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
def diagnose(log):
 stages=("before-ui","after-ui","after-video");sizes=((32,32),(854,480),(896,480))
 expected=(32,128,223,255)
 raw=[x.split("[OSConsole] ",1)[1].strip() for x in log.splitlines() if "[OSConsole] " in x]
 samples={};results={};surfaces={};states={};menus=[];roi=[];controls=[]
 for line in raw:
  if m:=re.fullmatch(r"KODI_APP_DIAG_SENTINEL stage=(\S+) size=(\d+)x(\d+) x=(\d+) y=(\d+) rgba=(\d+),(\d+),(\d+),(\d+)",line):
   stage,w,h,x,y,*rgba=m.groups();key=(stage,int(w),int(h));samples.setdefault(key,[]).append((int(x),int(y),tuple(map(int,rgba))))
  elif m:=re.fullmatch(r"KODI_APP_DIAG_READBACK stage=(\S+) size=(\d+)x(\d+) fbo=([a-fA-F0-9]+) setup=([a-fA-F0-9]+) gl=([a-fA-F0-9]+) max_error=(\d+)",line):
   stage,w,h,fb,setup,gl,error=m.groups();results.setdefault((stage,int(w),int(h)),[]).append((int(fb,16),int(setup,16),int(gl,16),int(error)))
  elif m:=re.fullmatch(r"KODI_APP_DIAG_SURFACE stage=(\S+) texture=(\d+) width=(\d+) height=(\d+) pitch=(\d+) tile=(\d+) format=([a-fA-F0-9]+) use=([a-fA-F0-9]+) bytes=(\d+)",line):
   stage,t,w,h,pitch,tile,fmt,use,n=m.groups();surfaces.setdefault((stage,int(w),int(h)),[]).append(dict(texture=int(t),pitch=int(pitch),tile=int(tile),format=int(fmt,16),use=int(use,16),bytes=int(n)))
  elif m:=re.fullmatch(r"KODI_APP_DIAG_STATE stage=(\S+) viewport=(-?\d+),(-?\d+),(\d+),(\d+) draw=(\d+) read=(\d+) restore_gl=([a-fA-F0-9]+)",line):
   stage,*fields=m.groups();states.setdefault(stage,[]).append([*map(int,fields[:-1]),int(fields[-1],16)])
  elif m:=re.fullmatch(r"KODI_APP_DIAG_MENU viewport=(-?\d+),(-?\d+),(\d+),(\d+) fbo=(\d+)",line):menus.append(tuple(map(int,m.groups())))
  elif m:=re.fullmatch(r"KODI_APP_DIAG_MENU_ROI index=(\d+) x=(\d+) y=(\d+) rgba=(\d+),(\d+),(\d+),(\d+) expected=(\d+),(\d+),(\d+),(\d+)",line):roi.append(tuple(map(int,m.groups())))
  elif m:=re.fullmatch(r"KODI_APP_DIAG_MENU_CONTROL x=(\d+) y=(\d+) rgba=(\d+),(\d+),(\d+),(\d+)",line):controls.append(tuple(map(int,m.groups())))
 complete=True;rows=[]
 for stage in stages:
  complete=complete and len(states.get(stage,[]))==1 and states[stage][0][-1]==0
  for w,h in sizes:
   key=(stage,w,h);p=samples.get(key,[]);r=results.get(key,[]);s=surfaces.get(key,[])
   coordinates=[(0,0),(w//2,h//2),(w-1,h-1)]
   actual=max((abs(v-e) for _,_,rgba in p for v,e in zip(rgba,expected)),default=255)
   valid=(len(r)==1 and len(s)==1 and s[0]["texture"]>0 and s[0]["pitch"]>=w and
          r[0][0]==0x8CD5 and r[0][1]==0 and r[0][2]==0 and r[0][3]==actual and
          [(x,y) for x,y,_ in p]==coordinates and all(0<=v<=255 for _,_,rgba in p for v in rgba))
   complete=complete and valid
   rows.append(dict(stage=stage,width=w,height=h,samples=p,result=r,surface=s,verified=valid))
 targets=[(90,150),(213,150),(336,150),(90,330),(213,330),(336,330)]
 reference=[(200,20,90,255),(50,210,110,255),(30,180,210,255),(31,13,7,255),(96,160,224,255),(220,90,30,255)]
 complete=complete and bool(menus) and len(roi)==6*len(menus) and len(controls)==2*len(menus) and len(surfaces.get(("menu",854,480),[]))==len(menus)
 for k,menu in enumerate(menus):
  complete=complete and tuple(menu[:4])==(0,0,854,480) and menu[4]>0
  for i,q in enumerate(roi[6*k:6*k+6]):
   complete=complete and q[:3]==(i,*targets[i]) and q[7:]==reference[i] and all(0<=v<=255 for v in q[3:7])
  complete=complete and [q[:2] for q in controls[2*k:2*k+2]]==[(1,1),(27,240)]
 return dict(complete=bool(complete),probes=rows,states=states,menu_surfaces=surfaces.get(("menu",854,480),[]),menus=menus,roi=roi,controls=controls)
def test_diagnostic_parser():
 # Unit test del parser soltanto: non e' una prova di framebuffer.
 lines=[]
 def add(v):lines.append("[OSConsole] "+v)
 for stage in ("before-ui","after-ui","after-video"):
  for w,h in ((32,32),(854,480),(896,480)):
   add(f"KODI_APP_DIAG_SURFACE stage={stage} texture=7 width={w} height={h} pitch={w} tile=1 format=1a use=3 bytes={w*h*4}")
   for x,y in ((0,0),(w//2,h//2),(w-1,h-1)):add(f"KODI_APP_DIAG_SENTINEL stage={stage} size={w}x{h} x={x} y={y} rgba=32,128,223,255")
   add(f"KODI_APP_DIAG_READBACK stage={stage} size={w}x{h} fbo=8cd5 setup=0 gl=0 max_error=0")
  add(f"KODI_APP_DIAG_STATE stage={stage} viewport=0,0,854,480 draw=0 read=0 restore_gl=0")
 add("KODI_APP_DIAG_SURFACE stage=menu texture=8 width=854 height=480 pitch=896 tile=1 format=1a use=3 bytes=1720320")
 add("KODI_APP_DIAG_MENU viewport=0,0,854,480 fbo=9")
 for i,(x,y,rgba) in enumerate(((90,150,"200,20,90,255"),(213,150,"50,210,110,255"),(336,150,"30,180,210,255"),(90,330,"31,13,7,255"),(213,330,"96,160,224,255"),(336,330,"220,90,30,255"))):
  add(f"KODI_APP_DIAG_MENU_ROI index={i} x={x} y={y} rgba={rgba} expected={rgba}")
 add("KODI_APP_DIAG_MENU_CONTROL x=1 y=1 rgba=26,51,77,102")
 add("KODI_APP_DIAG_MENU_CONTROL x=27 y=240 rgba=0,255,0,255")
 assert diagnose("\n".join(lines))["complete"]
 for i in range(len(lines)):
  assert not diagnose("\n".join(lines[:i]+lines[i+1:]))["complete"]
 assert not diagnose("\n".join(lines).replace("max_error=0","max_error=255",1))["complete"]
 print("KODI_APP_DIAGNOSTIC_PARSER_UNIT_PASS negatives="+str(len(lines)+1))
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--self-test",action="store_true")
 p.add_argument("--mode",choices=("jit","interp"))
 p.add_argument("--oracle-root",type=Path,required=True);p.add_argument("--provider-proof",type=Path)
 for arg in ("package","artifact","output","native-run","native-artifacts"):p.add_argument("--"+arg,type=Path)
 a=p.parse_args()
 gate,app=load_gate(a.oracle_root)
 if a.self_test:gate.selftest();test_diagnostic_parser();return 0
 if not all((a.mode,a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_proof)):p.error("input immutabili richiesti")
 pin=json.loads((Path(__file__).resolve().parent/"pin.json").read_text())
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
 proof["diagnostics"]=diagnose(log)
 proof["diagnostic_verified"]=proof["diagnostics"]["complete"]
 proof["ok"]=proof["ok"] and proof["diagnostic_verified"] and proof["host_verified"] and (proof["cemu_sha256"],proof["manifest_sha256"])==expected and locked_verify(a.package)==expected
 (out/"summary.json").write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
 return 0 if proof["ok"] else 1
if __name__=="__main__":raise SystemExit(main())
