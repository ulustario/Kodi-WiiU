#!/usr/bin/env python3
"""Stage source-first dei solver e del tracker; configurazione/viewport espliciti."""
import hashlib,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
pins={"DirtyRegion.h":"51af101b10268734a8fc05e3b3239ab20a7bfe79","DirtyRegionSolvers.cpp":"58c32a12121e3c782aaa86729140c316c5fafa9d","DirtyRegionSolvers.h":"ace6264a9e3cbb93e52cbdd583be3601ded79afb","DirtyRegionTracker.cpp":"a016601ad9e6e1ad624ac559936ddd8b7e60bf90","DirtyRegionTracker.h":"697cb6405f6db1a27af2a1d6876cf746b3f05a38","IDirtyRegionSolver.h":"6702d07db256f899b5304521e029eaaa37d8e982"}
def replace(raw,a,b,n=1):
 a,b=a.encode(),b.encode()
 if raw.count(a)!=n:raise ValueError(a)
 return raw.replace(a,b)
geometry=(src/"xbmc/utils/Geometry.h").read_bytes()
if hashlib.sha1(b"blob "+str(len(geometry)).encode()+b"\0"+geometry).hexdigest()!="ba79b851e46634ee65cc6243443ac5fefcc3c2a1":raise ValueError("Geometry.h")
proof=["original Geometry.h "+hashlib.sha256(geometry).hexdigest()]
for path,sha in pins.items():
 raw=(src/"xbmc/guilib"/path).read_bytes()
 if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=sha:raise ValueError(path)
 proof.append("original "+path+" "+hashlib.sha256(raw).hexdigest())
 if path=="DirtyRegionSolvers.cpp":
  raw=replace(raw,'#include "windowing/GraphicContext.h"','#include "dirty_policy.hpp"')
  raw=replace(raw,"CServiceBroker::GetWinSystem()->GetGfxContext().GetViewWindow()","kodi_dirty_policy::Current().viewport",2)
 elif path=="DirtyRegionTracker.cpp":
  raw=replace(raw,'#include "guilib/DirtyRegion.h"','#include "DirtyRegion.h"')
  raw=replace(raw,'#include "ServiceBroker.h"','#include "dirty_policy.hpp"')
  raw=replace(raw,'#include "settings/AdvancedSettings.h"\n#include "settings/SettingsComponent.h"\n#include "utils/log.h"','#include "kodi_clog_original.h"')
  raw=replace(raw,'CServiceBroker::GetSettingsComponent()->GetAdvancedSettings()->m_guiAlgorithmDirtyRegions','kodi_dirty_policy::Current().algorithm')
  raw=replace(raw,'CServiceBroker::GetSettingsComponent()->GetAdvancedSettings()->m_guiVisualizeDirtyRegions','kodi_dirty_policy::Current().visualize')
 (out/path).write_bytes(raw)
 proof.append("staged "+path+" "+hashlib.sha256(raw).hexdigest())
(out/"proof.txt").write_text("\n".join(proof)+"\n")
