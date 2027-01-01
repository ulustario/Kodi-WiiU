#!/usr/bin/env python3
"""Condividi implementazioni originali già collegate dalla UI, conservando tutti gli altri corpi settings."""
from pathlib import Path
import hashlib,sys
source,stage,build=map(Path,sys.argv[1:4])
original=(stage/'kodi_settings_utils.cpp').read_bytes()
result=original
proof=[]
providers=build/'texture-source'
def body(path,first,last):
 return b"".join((source/path).read_bytes().splitlines(keepends=True)[first-1:last])
# Gli stessi corpi originali sono già presenti in manager/URL e nell'input GUI.
spec=(
 ("xbmc/utils/StringUtils.cpp",417,420,providers/'manager-string-utils.cpp'),
 ("xbmc/utils/StringUtils.cpp",722,742,providers/'bundle-string-utils.cpp'),
 ("xbmc/utils/StringUtils.cpp",759,789,providers/'bundle-string-utils.cpp'),
 ("xbmc/utils/StringUtils.cpp",791,796,providers/'manager-string-utils.cpp'),
 ("xbmc/utils/StringUtils.cpp",1550,1565,None),
 ("xbmc/URL.cpp",652,688,providers/'URL-local.cpp'),
)
for path,first,last,provider in spec:
 exact=body(path,first,last)
 assert result.count(exact)==1,(path,first,last)
 if provider is not None:
  assert exact in provider.read_bytes(),provider
 else:
  # Il gate CGUIImage/input deve già offrire lo stesso IsInteger originale.
  matches=[p for p in build.rglob('*.cpp') if exact in p.read_bytes()]
  assert matches,"missing exact original IsInteger GUI provider"
  provider=matches[0]
 result=result.replace(exact,b"",1)
 proof.append(f"{path}:{first}-{last} shared={provider.relative_to(build)} sha256={hashlib.sha256(exact).hexdigest()}")
(stage/'app_settings_utils.cpp').write_bytes(result)
(stage/'app-settings-shared-proof.txt').write_text("\n".join(proof)+"\n")
print("KODI_LOCAL_APP_SETTINGS_SHARED_PASS ranges=6")
