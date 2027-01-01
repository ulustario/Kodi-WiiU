#!/usr/bin/env python3
"""Pin verified prebuffered AV RPX and qualified combined provider; no physical sync or realtime decode claim."""
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,sys,tempfile
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={CI/'cemu-verified-runtime/launcher.py':'377ce16919dbc5c7e5fe3faf7d8e4f359574fc42',
 CI/'cemu-verified-runtime/install_runtime_deps.py':'53fa2b4b3073351c397386861260ee73faba5a2b',
 CI/'cemu-clear-experiment/verify_clear_package.py':'c559ef2ec7b7a121d2d4f62776d061d6e0c035d3',
 CI/'cemu-readback-views-experiment/verify_views_package.py':'77947fbfae31f00306c3b3d1250b29aae1b08262',
 CI/'cemu-readback-views-experiment/apply_readback_views_patch.py':'b1c157ae487a80fd8a1b499e1c475b5cf2fb0a37',
 CI/'cemu-readback-views-experiment/check_readback_views_logic.py':'747d80427ad92fa84b1124847142eb43c2437f47',
 CI.parent/'kodi-app-avdiag-gate/verify_guest.py':'db19cce8ef8928ba889e5fdb4d3035c9b996fc30'}
for path,want in PINS.items():
 raw=path.read_bytes()
 if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=want:raise ValueError('Oracle/provider mismatch '+str(path))
spec=importlib.util.spec_from_file_location('av_oracle',CI.parent/'kodi-app-avdiag-gate/verify_guest.py')
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
sys.path.insert(0,str(CI/'cemu-verified-runtime'))
import launcher
import install_runtime_deps as deps
PROVIDER_RUN=53149278761
PROVIDER_COMMIT='c04a76ddee57120d10a0f2b0d5352e0406631f06'
PROVIDER_ARTIFACT=18405288442
PROVIDER_ZIP='901cddc20144b878a8f1f3752e55d01f64fe7d200886b03073b7844fd673c0ab'
PROVIDER_SHA='4042a7ca23fa8a604981875b8ddb67e847dfb06814f82b67020418eb86b84973'
PROVIDER_MANIFEST='f6a3ed77182dd6f9ea8c5d1420742b27aac9647616efb2e1843fa4100724ca5c'
EXIT='The title terminated the process by calling coreinit.exit('
BRIDGE=['KODI_WIIU_PICTURE_DECODE hw=0 sent=8 before=8 after=8 timebase=1000000','KODI_PICTURE_TRACE cleanup_done hw=0 rc=0']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify_run(run,artifacts,run_id,source,artifact_id,name,zip_sha):
 if (run.get('id'),run.get('head_sha'),run.get('conclusion'))!=(run_id,source,'success'):raise ValueError('Run mismatch')
 entries=[a for a in artifacts.get('artifacts',[]) if a.get('id')==artifact_id]
 if len(entries)!=1:raise ValueError('Artifact ambiguous')
 a=entries[0]
 if (a.get('name'),a.get('digest'),a.get('expired'))!=(name,'sha256:'+zip_sha,False):raise ValueError('Artifact mismatch')
 if (a.get('workflow_run') or {}).get('id')!=run_id or (a.get('workflow_run') or {}).get('head_sha')!=source:raise ValueError('Artifact provenance mismatch')
def title_id(data):
 h=0x3416dcbf
 for v in data:h=(((h<<3)|(h>>29))+v)&0xffffffff
 return f'ffffffff{h:08x}'
def content_verify(directory,manifest):
 expected={}
 for line in manifest.read_text().splitlines():
  digest,name=line.split(None,1);p=Path(name.strip())
  if not p.parts or p.parts[0]!='content' or p.is_absolute() or '..' in p.parts or p in expected:raise ValueError('Content manifest path')
  expected[p]=digest
 actual={p.relative_to(directory) for p in (directory/'content').rglob('*') if p.is_file()}
 if actual!=set(expected):raise ValueError('Content inventory mismatch')
 for p,d in expected.items():
  if (directory/p).is_symlink() or sha(directory/p)!=d:raise ValueError('Content hash mismatch '+str(p))
def verify_artifact(artifact,pin):
 inventory={str(p.relative_to(artifact)) for p in artifact.rglob('*') if p.is_file()}
 if inventory!=set(pin['hashes']):raise ValueError('Artifact inventory mismatch')
 for name,digest in pin['hashes'].items():
  p=artifact/name
  if not p.is_file() or p.is_symlink() or sha(p)!=digest:raise ValueError('Artifact mismatch '+name)
 rpx=artifact/'kodi-wiiu-app-avdiag.rpx';raw=rpx.read_bytes()
 if len(raw)!=pin['rpx_size'] or raw[:7]!=b'\x7fELF\x01\x02\x01' or raw[16:20]!=b'\xfe\x01\x00\x14' or title_id(raw)!=pin['title']:raise ValueError('RPX format/title mismatch')
 if (artifact/'source-commit.txt').read_text().splitlines()!=[pin['source']]:raise ValueError('Source mismatch')
 content_verify(artifact,artifact/'content.sha256')
 for sym in ('AXAcquireVoice','AXGetVoiceOffsets','AXQuit','kodiwiiu::audio_start(','kodiwiiu::audio_poll()','kodi_local_playback::PlayFixture(','kodi_video_present::VideoPresenter::Present(','GX2GL_Present','Display::PresentTexture(','CDVDVideoCodecFFmpeg::GetPictureCommon('):
  if sym not in (artifact/'avdiag-symbols.txt').read_text():raise ValueError('Native symbol missing '+sym)
 build=(artifact/'build.log').read_text()
 for marker in ('KODI_AVDIAG_ORACLE_SELFTEST_PASS','KODI_AVDIAG_SINGLE_DISPLAY_STAGE_PASS','KODI_AVDIAG_BUILD_PASS'):
  if marker not in build:raise ValueError('Build proof missing '+marker)
 return rpx
provider_verify=None
def load_provider(source):
 global provider_verify
 root=Path(source).resolve()
 if subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()!=PROVIDER_COMMIT:raise ValueError('Provider source checkout mismatch')
 subprocess.run(['git','-C',str(root),'diff','--quiet','HEAD','--','ci'],check=True)
 path=root/'ci/cemu-combined-vfs-truncate/verify_combined_package.py'
 raw=path.read_bytes()
 if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!='de53501da6fd0ea1313b0daa109345893040007c':raise ValueError('Provider verifier mismatch')
 spec=importlib.util.spec_from_file_location('boundary_combined_verifier',path)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);provider_verify=m.verify
 return m
def locked_verify(package):
 if provider_verify is None:raise ValueError('Provider source not loaded')
 actual=provider_verify(package)
 if actual!=(PROVIDER_SHA,PROVIDER_MANIFEST):raise ValueError('Provider not exact qualified combined')
 return actual
def install_deps(package,output):
 locked_verify(package)
 # Actual combined ELF has exactly the same 43 DT_NEEDED as verified installer map.
 deps.CEMU_SHA=PROVIDER_SHA;deps.MANIFEST_SHA=PROVIDER_MANIFEST
 deps.TOOLS=deps.TOOLS+('imagemagick',)
 before=sys.argv;sys.argv=['install_runtime_deps.py','--package',str(package),'--output',str(output)]
 try:deps.main()
 finally:sys.argv=before

def verify_deps(proof):
 if (proof.get('runtime_only'),proof.get('provider_binary_sha256'),proof.get('provider_manifest_sha256'),proof.get('ubuntu_contents_index_sha256'))!=(True,PROVIDER_SHA,PROVIDER_MANIFEST,deps.INDEX_SHA):raise ValueError('Runtime proof mismatch')
 actual=proof.get('actual_direct_sonames',{})
 if set(actual)!=set(deps.SONAMES):raise ValueError('Runtime SONAME mismatch')
 for name,row in actual.items():
  if row.get('package')!=deps.SONAMES[name] or row.get('architecture')!='amd64' or not row.get('version') or not row.get('loaded_path'):raise ValueError('Runtime package mismatch '+name)
 if not proof.get('extra_runtime_packages',{}).get('imagemagick',{}).get('version'):raise ValueError('Screenshot runtime missing')

def trace_check(log):
 guard=re.compile(r'CEMU_LINEAR_STAGING_GUARD match=1 src_flags=(0|3) dst_flags=0 src_pitch=(\d+) dst_pitch=(\d+) src_tile=1 dst_tile=16$')
 copy=re.compile(r'CEMU_LINEAR_STAGING_COPY width=854 height=480 src_flags=(0|3) dst_flags=0 src_pitch=(\d+) dst_pitch=(\d+) src_tile=1 dst_tile=0$')
 count=0;pending=None;phases=[]
 for line in log.splitlines():
  if 'CEMU_LINEAR_STAGING_GUARD' in line:
   m=guard.search(line)
   if not m:
    if 'match=0 ' in line and pending is None:continue
    return False
   if pending is not None or int(m[2])<854 or int(m[3])<854:return False
   pending=(int(m[1]),int(m[2]),int(m[3]))
  elif 'CEMU_LINEAR_STAGING_COPY' in line:
   m=copy.search(line)
   if not m or pending!=(int(m[1]),int(m[2]),int(m[3])):return False
   pending=None;count+=1
  elif '[OSConsole] KODI_AVDIAG_MENU ' in line or '[OSConsole] KODI_AVDIAG_PIXELS ' in line or '[OSConsole] KODI_AVDIAG_UPLOAD ' in line:
   phases.append(count);count=0
 return pending is None and count==0 and phases==[6]+[1]*8+[1]*8+[6]+[1]*8+[1]*8+[6]
def classify(log,title,mode):
 rows=log.splitlines();raw=[];terminal=[];exits=[];titles=[]
 for i,line in enumerate(rows):
  if EXIT in line:exits.append((i,line))
  if 'Generated placeholder TitleId: ' in line:titles.append((i,line))
  if '[OSConsole] ' not in line:continue
  val=line.split('[OSConsole] ',1)[1].strip();raw.append(val)
  if val==oracle.PASS:terminal.append(i)
 if any('KODI_AVDIAG_' in line or 'KODI_WIIU_AX_PCM_READY' in line for line in rows if '[OSConsole] ' not in line):return False
 try:pixels=oracle.verify(log)
 except ValueError:return False
 app=[x for x in raw if x.startswith('KODI_AVDIAG_') or x.startswith('KODI_WIIU_AX_PCM_READY')]
 order=[x for x in raw if x.startswith('KODI_AVDIAG_') or x.startswith('KODI_WIIU_AX_PCM_READY') or x.startswith('KODI_WIIU_PICTURE_DECODE') or x.startswith('KODI_PICTURE_TRACE cleanup_done')]
 expected=[]
 for x in app:
  if x.startswith('KODI_AVDIAG_DECODE '):expected.extend(BRIDGE)
  expected.append(x)
 return pixels==6558720 and order==expected and len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith('coreinit.exit(0)') and len(titles)==1 and titles[0][1].endswith(title) and titles[0][0]<terminal[0] and launcher.mode_verified(log,mode,lambda l:'KODI_AVDIAG_MENU session=0 ' in l) and not any(x in log for x in ('CEMU_PPC_TRAP_TAKEN','KODI_SHADER_GL_ERROR','KODI_GL_ERROR')) and trace_check(log)
def main():
 p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--install-deps',action='store_true');p.add_argument('--mode',choices=('jit','interp'))
 for arg in ('package','artifact','output','native-run','native-artifacts','provider-run','provider-artifacts','pin','deps-proof','provider-source'):p.add_argument('--'+arg,type=Path)
 a=p.parse_args()
 if a.install_deps:
  if not a.package or not a.output or not a.provider_source:p.error('package/output/provider source required')
  load_provider(a.provider_source)
  install_deps(a.package,a.output);return 0
 if a.self_test:
  oracle.selftest()
  g='CEMU_LINEAR_STAGING_GUARD match=1 src_flags=0 dst_flags=0 src_pitch=896 dst_pitch=854 src_tile=1 dst_tile=16'
  c='CEMU_LINEAR_STAGING_COPY width=854 height=480 src_flags=0 dst_flags=0 src_pitch=896 dst_pitch=854 src_tile=1 dst_tile=0'
  rows=[]
  for n in [6]+[1]*8+[1]*8+[6]+[1]*8+[1]*8+[6]:rows.extend([g,c]*n);rows.append('[OSConsole] KODI_AVDIAG_'+('MENU ' if n==6 else 'PIXELS '))
  assert trace_check('\n'.join(rows)) and not trace_check('\n'.join(rows[1:]))
  assert not trace_check('\n'.join(rows).replace('src_flags=0','src_flags=3',1))
  assert trace_check('\n'.join(rows).replace('src_flags=0','src_flags=3',2))
  assert not trace_check('\n'.join(rows).replace('src_flags=0','src_flags=1',2))
  # Construct an explicitly synthetic marker stream only to test rejection.
  def synthetic(mode):
   title='ffffffff12345678';cpu=launcher.cpu_probe.DISABLED if mode=='interp' else launcher.cpu_probe.INITIALIZED
   lines=['Generated placeholder TitleId: '+title,cpu]
   def emit(x):lines.append('[OSConsole] '+x)
   def menu(n):
    lines.extend([g,c]*6);emit(f'KODI_AVDIAG_MENU session={n} samples=6 max_error=0 mirror=1')
   menu(0);emit('KODI_AVDIAG_START surfaces=1 texture=19 logical=854x480 rate=48000 frames=15360 prebuffered=1')
   for sess,num in ((1,8),(2,2)):
    emit(f'KODI_AVDIAG_TOUCH session={sess} play=1 real_route=1')
    for i,crc in enumerate(oracle.CRCS):
     emit(f'KODI_AVDIAG_STATE session={sess} index={i} phase=before program=0 vao=0 fbo=0 gl=0');emit(f'KODI_AVDIAG_STATE session={sess} index={i} phase=after program=0 vao=0 fbo=0 gl=0');lines.extend([g,c]);emit(f'KODI_AVDIAG_READBACK_RESTORE session={sess} index={i} draw=0 read=0 gl=0');emit(f'KODI_AVDIAG_PIXELS session={sess} index={i} pixels=409920 max_error=3 texture=19');emit(f'KODI_AVDIAG_PREBUFFER session={sess} index={i} pts={i*40000} crc={crc}');emit(f'KODI_AVDIAG_BOUNDARY session={sess} index={i} rc=0 gl=0 video_mirror=0')
    for x in BRIDGE:emit(x)
    emit(f'KODI_AVDIAG_DECODE session={sess} ok=1 decoded=8 rendered=8 retained=1 released=1')
    for i in range(8):
     lines.extend([g,c]);emit(f'KODI_AVDIAG_UPLOAD session={sess} index={i} texture={20+i} bytes=1639680 differences=0 gl=0')
    emit(f'KODI_AVDIAG_UPLOAD_RESTORE session={sess} texture=19 ok=1');emit(oracle.READY)
    for i in range(num):
     for stage,off in (('BEFORE',48),('AFTER',576)):
      n=i*1920+off;emit(f'KODI_AVDIAG_{stage} session={sess} index={i} sample={n} left={n} right={n} clock={n*1000000//48000} delay={15360-n}')
     emit(f'KODI_AVDIAG_PRESENT session={sess} index={i} texture={20+i} pts={i*40000} crc={oracle.CRCS[i]} mirror=1')
    if sess==1:
     emit('KODI_AVDIAG_DRAIN session=1 consumed=15360 left=15359 right=15359 clock=320000 delay=0');emit('KODI_AVDIAG_AUDIO_CLOSE session=1 abort=0 stopped=1 poll_error=0 closed=1')
    else:
     emit('KODI_AVDIAG_TOUCH session=2 back=1 real_route=1 consumed=3840');emit('KODI_AVDIAG_AUDIO_CLOSE session=2 abort=1 stopped=1 poll_error=1 closed=1')
    menu(sess);emit(f'KODI_AVDIAG_SESSION session={sess} stop={int(sess==2)} presented={num}')
   emit('KODI_AVDIAG_TEARDOWN clean=1');emit(oracle.PASS);lines.append(EXIT+'0)')
   return title,lines
  for mode in ('jit','interp'):
   title,lines=synthetic(mode)
   def test(x):return classify('\n'.join(x),title,mode)
   assert test(lines)
   for i in range(len(lines)):assert not test(lines[:i]+lines[i+1:])
   assert not classify('\n'.join(lines),title,'jit' if mode=='interp' else 'interp')
   assert not test(lines+['CEMU_PPC_TRAP_TAKEN'])
  print('KODI_AVDIAG_REAL_STAGING_TRACE_SELFTEST_PASS 50 pairs');return 0
 if not all((a.mode,a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.pin,a.deps_proof,a.provider_source)):p.error('immutable inputs required')
 load_provider(a.provider_source)
 pin=json.loads(a.pin.read_text())
 verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),pin['run'],pin['source'],pin['artifact'],'wiiu-app-avdiag',pin['zip_sha'])
 verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_COMMIT,PROVIDER_ARTIFACT,'cemu-combined-vfs-truncate-package',PROVIDER_ZIP)
 verify_deps(json.loads(a.deps_proof.read_text()))
 expected=locked_verify(a.package);launcher.verify_patched_package=locked_verify
 rpx=verify_artifact(a.artifact,pin);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 def done(log):return bool(re.search(re.escape(EXIT)+r'\d+\)',log))
 with tempfile.TemporaryDirectory(prefix='kodi-avdiag-') as tmp:
  root=Path(tmp);target=root/'code'/rpx.name;target.parent.mkdir();shutil.copyfile(rpx,target);shutil.copytree(a.artifact/'content',root/'content')
  if sha(target)!=pin['hashes'][rpx.name]:raise ValueError('RPX copy mismatch')
  content_verify(root,a.artifact/'content.sha256')
  # Nessun screenshot nel ciclo temporizzato; solo a fine guest, se possibile.
  result=launcher.run_guest(a.package,target,out,a.mode,900,done,capture=True)
 log=result.pop('log');ok=classify(log,pin['title'],a.mode)
 host=result['host_process_rc']==0 and result['harness_reason'] in ('GUEST_TERMINAL','EMULATOR_EXITED') and (result['harness_reason']=='GUEST_TERMINAL' or not result['host_stopped_by_harness'])
 ok=ok and host and (result['cemu_sha256'],result['manifest_sha256'])==expected and locked_verify(a.package)==expected
 summary=dict(ok=ok,mode=a.mode,native_source=pin['source'],rpx_sha256=pin['hashes'][rpx.name],provider_run=PROVIDER_RUN,prebuffered_submission_only=True,offscreen_boundary_before_audio=True,realtime_decode_verified=False,physical_sync_verified=False,host_verified=host,real_staging_copy_verified=trace_check(log),runtime=result)
 if ok:summary.update(pixels_verified=6558720,uploaded_bytes_verified=26234880,offscreen_frame_boundaries=16,video_submissions=10,actual_ax_clock_deadline_verified=True,guest_exit=0)
 (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2));return 0 if ok else 1
if __name__=='__main__':raise SystemExit(main())
