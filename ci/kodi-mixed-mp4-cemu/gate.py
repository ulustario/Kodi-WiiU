#!/usr/bin/env python3
"""Pin exact mixed MP4 decoder RPX and qualified combined provider; no playback claim."""
import argparse,hashlib,importlib.util,json,re,shutil,subprocess,sys,tempfile
from pathlib import Path
CI=Path(__file__).resolve().parents[1]
PINS={CI/'cemu-verified-runtime/launcher.py':'377ce16919dbc5c7e5fe3faf7d8e4f359574fc42',
 CI/'cemu-verified-runtime/install_runtime_deps.py':'53fa2b4b3073351c397386861260ee73faba5a2b',
 CI/'cemu-clear-experiment/verify_clear_package.py':'c559ef2ec7b7a121d2d4f62776d061d6e0c035d3',
 CI/'cemu-readback-views-experiment/verify_views_package.py':'77947fbfae31f00306c3b3d1250b29aae1b08262',
 CI/'cemu-readback-views-experiment/apply_readback_views_patch.py':'b1c157ae487a80fd8a1b499e1c475b5cf2fb0a37',
 CI/'cemu-readback-views-experiment/check_readback_views_logic.py':'747d80427ad92fa84b1124847142eb43c2437f47',
 CI.parent/'kodi-mixed-mp4-gate/verify_guest.py':'88f59ae581a9420ddb9598ccca6fb12239c149c4'}
for path,want in PINS.items():
 raw=path.read_bytes()
 if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=want:raise ValueError('Oracle/provider mismatch '+str(path))
spec=importlib.util.spec_from_file_location('av_oracle',CI.parent/'kodi-mixed-mp4-gate/verify_guest.py')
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
def verify_artifact(artifact,pin):
 inventory={str(p.relative_to(artifact)) for p in artifact.rglob('*') if p.is_file()}
 if inventory!=set(pin['hashes']):raise ValueError('Artifact inventory mismatch')
 for name,digest in pin['hashes'].items():
  p=artifact/name
  if not p.is_file() or p.is_symlink() or sha(p)!=digest:raise ValueError('Artifact mismatch '+name)
 rpx=artifact/'kodi-wiiu-mixed.rpx';raw=rpx.read_bytes()
 if len(raw)!=pin['rpx_size'] or raw[:7]!=b'\x7fELF\x01\x02\x01' or raw[16:20]!=b'\xfe\x01\x00\x14' or title_id(raw)!=pin['title']:raise ValueError('RPX format/title mismatch')
 if (artifact/'source-commit.txt').read_text().splitlines()!=[pin['source']]:raise ValueError('Source mismatch')
 if (artifact/'SHA256SUMS').read_text().splitlines()!=[pin['hashes'][rpx.name]+'  '+rpx.name]:raise ValueError('RPX manifest mismatch')
 config=(artifact/'config.h').read_text();components=(artifact/'config_components.h').read_text()
 for key in ('H264_DECODER','H264_PARSER','AAC_DECODER','PCM_S16LE_DECODER','PCM_S16BE_DECODER','MOV_DEMUXER'):
  if f'#define CONFIG_{key} 1' not in components.splitlines():raise ValueError('Decoder config mismatch '+key)
 for key in ('CONFIG_NETWORK','CONFIG_SWRESAMPLE','ARCH_PPC','HAVE_ALTIVEC','HAVE_VSX'):
  if f'#define {key} 0' not in config.splitlines():raise ValueError('Config mismatch '+key)
 if '#define HAVE_BIGENDIAN 1' not in config.splitlines() or re.search(r'^#define CONFIG_[A-Z0-9_]+_PROTOCOL 1$',components,re.M):raise ValueError('Endian/protocol mismatch')
 symbols=(artifact/'elf-nm.txt').read_text()
 for sym in ('avformat_open_input','av_read_frame','avformat_close_input','avcodec_find_decoder','avcodec_send_packet','avcodec_receive_frame','avcodec_free_context','av_frame_ref','av_frame_free','av_packet_free','avio_alloc_context','avio_context_free','av_channel_layout_compare'):
  if not re.search(r'\sT '+sym+r'$',symbols,re.M):raise ValueError('Native symbol missing '+sym)
 for sym in ('ff_h264_decoder','ff_aac_decoder','ff_pcm_s16le_decoder','ff_pcm_s16be_decoder'):
  if not re.search(r'\s[DdRr] '+sym+r'$',symbols,re.M):raise ValueError('Native decoder missing '+sym)
 if re.search(r'\s(T|D) (swr_alloc|swr_convert|AXAcquireVoice|GX2DrawDone)$',symbols,re.M) or 'kodiwiiu::mixed::decode(' not in symbols:raise ValueError('Unexpected native linkage')
 build=(artifact/'build.log').read_text()
 for marker in ('KODI_MIXED_FIXTURE_STAGE_PASS','KODI_MIXED_AUDIO_SOURCE_STAGE_PASS','KODI_MIXED_NATIVE_ORACLE_SELFTEST_PASS','KODI_MIXED_NATIVE_FORMAT_PASS','KODI_MIXED_NATIVE_BUILD_PASS'):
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
 before=sys.argv;sys.argv=['install_runtime_deps.py','--package',str(package),'--output',str(output)]
 try:deps.main()
 finally:sys.argv=before

def verify_deps(proof):
 if (proof.get('runtime_only'),proof.get('provider_binary_sha256'),proof.get('provider_manifest_sha256'),proof.get('ubuntu_contents_index_sha256'))!=(True,PROVIDER_SHA,PROVIDER_MANIFEST,deps.INDEX_SHA):raise ValueError('Runtime proof mismatch')
 actual=proof.get('actual_direct_sonames',{})
 if set(actual)!=set(deps.SONAMES):raise ValueError('Runtime SONAME mismatch')
 for name,row in actual.items():
  if row.get('package')!=deps.SONAMES[name] or row.get('architecture')!='amd64' or not row.get('version') or not row.get('loaded_path'):raise ValueError('Runtime package mismatch '+name)

def classify(log,title,mode):
 rows=log.splitlines();raw=[];terminal=[];exits=[];titles=[]
 for i,line in enumerate(rows):
  if EXIT in line:exits.append((i,line))
  if 'Generated placeholder TitleId: ' in line:titles.append((i,line))
  if '[OSConsole] ' not in line:continue
  val=line.split('[OSConsole] ',1)[1].strip()
  if val.startswith('KODI_MIXED_'):raw.append(val)
  if val==oracle.terminal(True):terminal.append(i)
 if any('KODI_MIXED_' in line for line in rows if '[OSConsole] ' not in line):return False
 try:total=oracle.verify(log,True)
 except ValueError:return False
 return total==(165888,92160) and len(terminal)==1 and len(exits)==1 and exits[0][0]>terminal[0] and exits[0][1].endswith('coreinit.exit(0)') and len(titles)==1 and titles[0][1].endswith(title) and titles[0][0]<terminal[0] and launcher.mode_verified(log,mode,lambda l:'KODI_MIXED_START ' in l)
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
  # Positive synthetic classifier shape is test-only; every removed marker must fail.
  def synthetic(mode):
   title='ffffffff12345678';cpu=launcher.cpu_probe.DISABLED if mode=='interp' else launcher.cpu_probe.INITIALIZED
   lines=['Generated placeholder TitleId: '+title,cpu]
   def emit(x):lines.append('[OSConsole] '+x)
   emit('KODI_MIXED_START avcodec=60.3.100 avformat=60.3.100 rate=48000 resample=0')
   for c in ('aac','pcm_le','pcm_be'):
    for i,crc in enumerate(oracle.CRCS):emit(f'KODI_MIXED_VIDEO codec={c} index={i} pts={i*40000} duration=40000 crc={crc} owned=1')
    n=16 if c=='aac' else 15;peak='918,1752' if c=='aac' else '1234,2345';nonzero='242,361' if c=='aac' else '1,1'
    emit(f'KODI_MIXED_AUDIO codec={c} rate=48000 channels=2 frames=15360 packets={n} blocks=15 first=0 end=15360 errors=0 max_error=0 different=0 peak={peak} pos=4800,12000 nonzero={nonzero} owned=1')
    emit(f'KODI_MIXED_DEMUX codec={c} formats=1 video_packets=8 audio_packets={n} switches={n} video_drain=1 audio_drain=1 held=1 released=1')
   for n in oracle.NEG:emit(f'KODI_MIXED_NEGATIVE name={n} rejected=1 clear=1')
   emit('KODI_MIXED_INVALID null=1 length=1');emit(oracle.terminal(True));lines.append(EXIT+'0)')
   return title,lines
  for mode in ('jit','interp'):
   title,lines=synthetic(mode)
   def test(x):return classify('\n'.join(x),title,mode)
   assert test(lines)
   for i in range(len(lines)):assert not test(lines[:i]+lines[i+1:])
   assert not classify('\n'.join(lines),title,'jit' if mode=='interp' else 'interp')
   assert not test(lines+['CEMU_PPC_TRAP_TAKEN'])
  print('KODI_MIXED_NATIVE_CLASSIFIER_SELFTEST_PASS');return 0
 if not all((a.mode,a.package,a.artifact,a.output,a.native_run,a.native_artifacts,a.provider_run,a.provider_artifacts,a.pin,a.deps_proof,a.provider_source)):p.error('immutable inputs required')
 load_provider(a.provider_source)
 pin=json.loads(a.pin.read_text())
 verify_run(json.loads(a.native_run.read_text()),json.loads(a.native_artifacts.read_text()),pin['run'],pin['source'],pin['artifact'],'wiiu-mixed-mp4-gate',pin['zip_sha'])
 verify_run(json.loads(a.provider_run.read_text()),json.loads(a.provider_artifacts.read_text()),PROVIDER_RUN,PROVIDER_COMMIT,PROVIDER_ARTIFACT,'cemu-combined-vfs-truncate-package',PROVIDER_ZIP)
 verify_deps(json.loads(a.deps_proof.read_text()))
 expected=locked_verify(a.package);launcher.verify_patched_package=locked_verify
 rpx=verify_artifact(a.artifact,pin);out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 def done(log):return bool(re.search(re.escape(EXIT)+r'\d+\)',log))
 with tempfile.TemporaryDirectory(prefix='kodi-mixed-mp4-') as tmp:
  root=Path(tmp);target=root/'code'/rpx.name;target.parent.mkdir();shutil.copyfile(rpx,target)
  if sha(target)!=pin['hashes'][rpx.name]:raise ValueError('RPX copy mismatch')
  # Screenshot solo a fine guest, se possibile.
  result=launcher.run_guest(a.package,target,out,a.mode,180,done,capture=False)
 log=result.pop('log');ok=classify(log,pin['title'],a.mode)
 host=result['host_process_rc']==0 and result['harness_reason'] in ('GUEST_TERMINAL','EMULATOR_EXITED') and (result['harness_reason']=='GUEST_TERMINAL' or not result['host_stopped_by_harness'])
 ok=ok and host and (result['cemu_sha256'],result['manifest_sha256'])==expected and locked_verify(a.package)==expected
 summary=dict(ok=ok,mode=a.mode,native_source=pin['source'],rpx_sha256=pin['hashes'][rpx.name],provider_run=PROVIDER_RUN,decode_only=True,physical_sync_verified=False,playback_verified=False,host_verified=host,runtime=result)
 if ok:summary.update(video_frames=24,yuv_bytes_verified=165888,audio_samples_verified=92160,guest_exit=0)
 (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2));return 0 if ok else 1
if __name__=='__main__':raise SystemExit(main())
