#!/usr/bin/env python3
"""Host-only negative checks, not a native package qualification."""
import tempfile
from pathlib import Path
from package import file_map,fresh_config

def rejects(call):
    try:call()
    except ValueError:return
    raise AssertionError('Invalid cache payload accepted')

with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'installed';s=Path(d)/'source';t=Path(d)/'target'
    (p/'include').mkdir(parents=True);(s/'Include').mkdir(parents=True);t.mkdir()
    (p/'include/Python.h').write_bytes(b'x');(s/'Include/Python.h').write_bytes(b'x')
    (p/'include/pyconfig.h').write_bytes(b'config');(t/'pyconfig.h').write_bytes(b'config')
    assert len(file_map(p))==2;fresh_config(p,s,t)
    (t/'pyconfig.h').write_bytes(b'wrong');rejects(lambda:fresh_config(p,s,t));(t/'pyconfig.h').write_bytes(b'config')
    (s/'Include/Python.h').write_bytes(b'wrong');rejects(lambda:fresh_config(p,s,t));(s/'Include/Python.h').write_bytes(b'x')
    extra=p/'include/notheader.txt';extra.write_bytes(b'x');rejects(lambda:file_map(p));extra.unlink()
    link=p/'include/link.h';link.symlink_to('Python.h');rejects(lambda:file_map(p));link.unlink()
    fresh_config(p,s,t)
print('KODI_PY_BASE_CACHE_HOST_NEGATIVE_PASS')
