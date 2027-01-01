#!/usr/bin/env python3
"""Replay del solo profilo padded, con oracolo app storico intatto."""
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,tempfile
from pathlib import Path
ORACLE_COMMIT="9a4c30e609e53c287b1bb050833451e190ea5210"
def blob(path):
 data=path.read_bytes()
 return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def load_gate(root):
 root=root.resolve()
 if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=ORACLE_COMMIT:raise ValueError("Checkout oracoli storico non corrispondente")
 path=root/"ci/local-app-cemu/gate.py"
 if blob(path)!="5be61b3a965db3b7b06299d39602c309b2a2b21c":raise ValueError("Gate originale modificato")
 spec=importlib.util.spec_from_file_location("local_app_original_gate",path)
 gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
 return gate
def verify_artifact(gate,artifact,pin):
 for name,digest in pin["hashes"].items():
  p=artifact/name
  if not p.is_file() or p.is_symlink() or gate.sha(p)!=digest:raise ValueError("Artifact mismatch "+name)
 rpx=artifact/"kodi-wiiu-app-padded-selftest.rpx";raw=rpx.read_bytes()
 if len(raw)!=pin["rpx_size"] or raw[:7]!=b"\x7fELF\x01\x02\x01" or raw[16:20]!=b"\xfe\x01\x00\x14" or gate.title_id(raw)!=pin["title"]:raise ValueError("RPX format/title mismatch")
 if (artifact/"source-commit.txt").read_text().splitlines()!=[pin["source"]]:raise ValueError("Source mismatch")
 gate.content_verify(artifact,artifact/"content.sha256")
 return rpx
def padding_proof(log):
 raw=[x.split("[OSConsole] ",1)[1].strip() for x in log.splitlines() if "[OSConsole] " in x]
 rows=[];mirrors=[];menu_surfaces=[];menu_viewports=[]
 for line in raw:
  if m:=re.fullmatch(r"KODI_APP_PADDED_PIXELS stage=(menu|video) frame=(\d+) logical=854x480 padding=42x480 pixels=(\d+) max_error=(\d+) gl=([a-fA-F0-9]+)",line):
   stage,frame,n,err,gl=m.groups();rows.append((stage,int(frame),int(n),int(err),int(gl,16)))
  elif m:=re.fullmatch(r"KODI_APP_PADDED_MIRROR logical=854x480 storage=896x480 clip=(\d+),(\d+),(\d+),(\d+) crop=854/896 clamp=1",line):mirrors.append(tuple(map(int,m.groups())))
  elif m:=re.fullmatch(r"KODI_APP_DIAG_SURFACE stage=menu texture=(\d+) width=(\d+) height=(\d+) pitch=(\d+) tile=(\d+) format=([a-fA-F0-9]+) use=([a-fA-F0-9]+) bytes=(\d+)",line):
   t,w,h,pitch,tile,fmt,use,n=m.groups();menu_surfaces.append((int(t),int(w),int(h),int(pitch),int(tile),int(fmt,16),int(use,16),int(n)))
  elif m:=re.fullmatch(r"KODI_APP_DIAG_MENU viewport=(-?\d+),(-?\d+),(\d+),(\d+) fbo=(\d+)",line):menu_viewports.append(tuple(map(int,m.groups())))
 expected=[("menu",0)]+[("video",i) for i in range(8)]+[("menu",0)]+[("video",i) for i in range(2)]+[("menu",0)]
 valid=([r[:2] for r in rows]==expected and all(r[2]==20160 and r[3]<=1 and r[4]==0 for r in rows)
  and len(mirrors)==len(expected) and all(w>0 and h>0 and (h==w*480//854 or w==h*854//480) for x,y,w,h in mirrors)
  and len(set(mirrors))==1 and len(menu_surfaces)==3 and all(t>0 and (w,h,pitch,tile)==(896,480,896,1) and n>=pitch*h*4 for t,w,h,pitch,tile,fmt,use,n in menu_surfaces)
  and len(menu_viewports)==3 and all(v[:4]==(0,0,854,480) and v[4]>0 for v in menu_viewports))
 return dict(ok=valid,padding_rows=rows,mirrors=mirrors,menu_surfaces=menu_surfaces,menu_viewports=menu_viewports,padding_pixels=sum(r[2] for r in rows))
def unit():
 lines=[]
 def add(v):lines.append("[OSConsole] "+v)
 for k,stage in [*[(0,"menu")],*[(i,"video") for i in range(8)],(0,"menu"),*[(i,"video") for i in range(2)],(0,"menu")]:
  if stage=="menu":
   add("KODI_APP_DIAG_SURFACE stage=menu texture=8 width=896 height=480 pitch=896 tile=1 format=1a use=3 bytes=1720320")
   add("KODI_APP_DIAG_MENU viewport=0,0,854,480 fbo=1")
  add(f"KODI_APP_PADDED_PIXELS stage={stage} frame={k} logical=854x480 padding=42x480 pixels=20160 max_error=1 gl=0")
  add("KODI_APP_PADDED_MIRROR logical=854x480 storage=896x480 clip=0,0,1920,1079 crop=854/896 clamp=1")
 assert padding_proof("\n".join(lines))["ok"]
 for i in range(len(lines)):assert not padding_proof("\n".join(lines[:i]+lines[i+1:]))["ok"]
 assert not padding_proof("\n".join(lines).replace("max_error=1","max_error=2",1))["ok"]
 print("KODI_APP_PADDED_PARSER_UNIT_PASS negatives="+str(len(lines)+1))
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--self-test",action="store_true");p.add_argument("--mode",choices=("jit","interp"))
 p.add_argument("--oracle-root",type=Path,required=True)
 for arg in ("package","artifact","output","native-run","native-artifacts","provider-run","provider-artifacts","deps-proof"):p.add_argument("--"+arg,type=Path)
 a=p.parse_args();g=load_gate(a.oracle_root)
 if a.self_test:g.selftest();unit();return 0
 if not all((a.mode,a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.deps_proof)):p.error("input immutabili richiesti")
 pin=json.loads((Path(__file__).resolve().parent/"pin.json").read_text())
 g.verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),pin["run"],pin["source"],pin["artifact"],"wiiu-local-app",pin["zip_sha"])
 g.verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),g.PROVIDER_RUN,g.PROVIDER_COMMIT,g.PROVIDER_ARTIFACT,"cemu-trap-clear-experiment-package",g.PROVIDER_ZIP)
 g.verify_deps(json.loads(a.deps_proof.read_text()));g.verify_combined(a.package)
 g.launcher.verify_patched_package=g.verify_combined
 rpx=verify_artifact(g,a.artifact,pin);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 captured=set()
 def observe(log,env):
  for key,marker in (("menu",g.oracle.P+"MENU original="),("video",g.oracle.P+"FRAME index=0"),("restored",g.oracle.P+"MENU_RESTORED")):
   if marker in log and key not in captured:
    captured.add(key);g.launcher.cpu_probe.gate.capture(out/("screen-"+key+".png"),env)
 def done(log):return bool(re.search(re.escape(g.EXIT)+r"\d+\)",log))
 with tempfile.TemporaryDirectory(prefix="kodi-local-app-padded-") as tmp:
  root=Path(tmp);target=root/"code"/rpx.name;target.parent.mkdir()
  shutil.copyfile(rpx,target);shutil.copytree(a.artifact/"content",root/"content")
  if g.sha(target)!=pin["hashes"][rpx.name]:raise ValueError("Copy RPX mismatch")
  g.content_verify(root,a.artifact/"content.sha256")
  result=g.launcher.run_guest(a.package,target,out,a.mode,900,done,on_poll=observe,capture=True)
 log=result.pop("log");proof=g.classify_guest(log,pin["title"],a.mode)
 proof.update(result);proof["padding"]=padding_proof(log)
 proof["host_verified"]=result["host_process_rc"]==0 and result["harness_reason"] in ("GUEST_TERMINAL","EMULATOR_EXITED") and (result["harness_reason"]=="GUEST_TERMINAL" or not result["host_stopped_by_harness"])
 proof.update(mode=a.mode,source=pin["source"],rpx_sha256=pin["hashes"][rpx.name],expected_title=pin["title"],oracle_commit=ORACLE_COMMIT)
 proof["ok"]=proof["ok"] and proof["padding"]["ok"] and proof["host_verified"] and (proof["cemu_sha256"],proof["manifest_sha256"])==(g.PROVIDER_SHA,g.PROVIDER_MANIFEST)
 (out/"summary.json").write_text(json.dumps(proof,indent=2));print(json.dumps(proof,indent=2))
 return 0 if proof["ok"] else 1
if __name__=="__main__":raise SystemExit(main())
