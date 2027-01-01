#!/usr/bin/env python3
"""Verify the bounded genuine Kodi bridge host markers in order."""
import re,sys
from pathlib import Path
def verify(log):
    rows=[m.group(0) for m in re.finditer(r'KODI_MIXED_ORIGINAL_[^\r\n]*',log)]
    expected=[]
    for c,n,side,skip in [('aac',24,1,1024),('pcm_le',23,0,0),('pcm_be',23,0,0)]:
        expected.append(f'KODI_MIXED_ORIGINAL_PASS codec={c} packets={n} side={side} skip={skip} padding={n} pictures=8 reused=6 held=1 released=1 max_error=0')
    expected.extend('KODI_MIXED_ORIGINAL_REJECT name='+n+' clear=1' for n in ('rate','channels','offset','video_only','audio_only','extra_stream','short_audio','truncated'))
    expected.append('KODI_MIXED_ORIGINAL_HOST_PASS (DemuxUtils and Picture bodies, no full demux/player ABI)')
    if rows!=expected:raise ValueError('Original bridge marker mismatch')
    return len(rows)
if __name__=='__main__':print('KODI_MIXED_ORIGINAL_HOST_ORACLE_PASS',verify(Path(sys.argv[1]).read_text()))
