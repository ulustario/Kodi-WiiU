#!/usr/bin/env python3
"""Stage exact original Kodi factory helpers; no fake ServiceBroker or clock."""
from pathlib import Path
import hashlib
import subprocess
import sys
PIN='a3a448d26b8d560a65655dab2cd122994dc4e146'
BLOBS={
 'xbmc/cores/AudioEngine/AESinkFactory.cpp':'2504e032dea98cf0e73298c18a4bc9de7b090755',
 'xbmc/cores/AudioEngine/AESinkFactory.h':'18b2eff09cf60cbd459218a3a8fe643fcd386913',
 'xbmc/cores/AudioEngine/Interfaces/AESink.h':'5637c691e34d8df89f99a6df444619c85fdcd3e3',
 'xbmc/cores/AudioEngine/Utils/AEChannelInfo.cpp':'e3d74ca3a183b9ea19d75aeeb7ffe78eea06865e',
 'xbmc/cores/AudioEngine/Utils/AEChannelInfo.h':'1b59e5f11e167daeb89181810fde0273f95aac0c',
 'xbmc/cores/AudioEngine/Utils/AEChannelData.h':'71010bbf26384627d4da7feade4edd8c2c836ff0',
 'xbmc/cores/AudioEngine/Utils/AEAudioFormat.h':'c0638c1180c3ad02476b7eea3aeec65530dba17e',
 'xbmc/cores/AudioEngine/Utils/AEDeviceInfo.cpp':'87dc678f5f3ff89b2b7fd03209546ed83627ef64',
 'xbmc/cores/AudioEngine/Utils/AEDeviceInfo.h':'c28c29c9f68b412d9c84aeea2befd128027558b1',
 'xbmc/cores/AudioEngine/Utils/AEUtil.cpp':'81a5f1995a291698214775f62ec54761795ce53f',
 'xbmc/cores/AudioEngine/Utils/AEUtil.h':'6b5fc123c652fc5c9756dbffb1e1b69f86fcb285',
 'xbmc/cores/AudioEngine/Utils/AEStreamInfo.h':'dff809d137b879ad22e488da54992a0ad7972128',
 'xbmc/cores/AudioEngine/Utils/AEPackIEC61937.h':'7a6e72741c36b22c3972ca581055ce768215f2f0',
 'xbmc/cores/AudioEngine/Interfaces/AE.h':'a8562eaa42f773f1db78ca65137e7b78d21becda',
 'xbmc/utils/StringUtils.cpp':'2c77e58ebd70a151a6739fb5227a2bd8d72243cd',
 'xbmc/utils/StringUtils.h':'65471f9725001d870797cfb0c56e9c3bc05d17da',
 'xbmc/utils/TimeUtils.cpp':'95c5069c1160549c06bf12373d0d4b06b9b91e9c',
 'xbmc/utils/TimeUtils.h':'d7740d7c5757a2f8b1337e2e466fdfbdaa97d006',
 'xbmc/ServiceBroker.cpp':'fbcadb605322bd0ff9d5595706e3012f56a55022',
 'xbmc/ServiceBroker.h':'659b07d61d8866f79e543e3141ff01c8a569468c',
 'xbmc/utils/GlobalsHandling.h':'a51cc08d339e9004781ee87028d2ee8766175df8',
 'xbmc/platform/posix/PlatformDefs.h':'e6e59fe4cca909b9de0d3e8595d8bde845d50fe0',
}
def main():
 src,out=map(lambda x:Path(x).resolve(),sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
 if subprocess.check_output(['git','-C',str(src),'-c','safe.directory='+str(src),'rev-parse','HEAD'],text=True).strip()!=PIN:raise ValueError('Kodi pin mismatch')
 raws={}
 for name,want in BLOBS.items():
  raw=(src/name).read_bytes();got=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
  if got!=want:raise ValueError('Kodi blob mismatch '+name)
  raws[name]=raw
 report=['source='+PIN]+[f'blob {sha} {p}' for p,sha in BLOBS.items()]
 def section(path,a,b,first,last):
  name='xbmc/'+path;rows=raws[name].splitlines(keepends=True)[a-1:b]
  if len(rows)!=b-a+1 or rows[0].strip()!=first or rows[-1].strip()!=last:raise ValueError('source span mismatch '+path)
  raw=b''.join(rows);report.append(f'exact {name}:{a}-{b} sha256={hashlib.sha256(raw).hexdigest()}');return raw
 h=b'#include "kodi_clog_original.h"\n#include "ServiceBroker.h"\n#include "utils/StringUtils.h"\n#include "utils/TimeUtils.h"\n#include "cores/AudioEngine/Utils/AEUtil.h"\n#include <time.h>\nnamespace {\n'
 h+=section('utils/StringUtils.cpp',76,79,b'[[nodiscard]] constexpr char ToLowerAscii(char c)',b'}')+b'}\n'
 h+=section('utils/StringUtils.cpp',452,480,b'bool StringUtils::EqualsNoCase(const std::string &str1, const std::string &str2)',b'}')
 h+=section('ServiceBroker.cpp',317,328,b'IAE* CServiceBroker::GetActiveAE()',b'}')
 h+=section('utils/TimeUtils.cpp',27,57,b'int64_t CurrentHostCounter(void)',b'}')
 h+=section('cores/AudioEngine/Utils/AEUtil.cpp',22,38,b'void AEDelayStatus::SetDelay(double d)',b'}')
 (out/'original_bodies.cpp').write_bytes(h)
 (out/'utils').mkdir(exist_ok=True)
 # Actual previously verified bounded CLog implementation; not a fake log.
 # No use of CLog anywhere in full AESinkFactory.cpp.
 (out/'utils/log.h').write_text('#pragma once\n#include "kodi_clog_original.h"\n')
 (out/'factory-source-proof.txt').write_text('\n'.join(report)+'\n')
 print('KODI_AE_FACTORY_SOURCE_STAGE_PASS')
if __name__=='__main__':main()
