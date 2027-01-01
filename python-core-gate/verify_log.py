#!/usr/bin/env python3
"""Strict host/guest raw marker oracle. The synthetic callback is not a Kodi API."""
import argparse
from pathlib import Path
import re


def verify(lines, platform):
    steps = [
        re.compile(r'KODI_PY_CORE_INIT version=3\.11\.7\b.* platform=' + re.escape(platform) + r' isolated=1\b'),
        re.compile(r'KODI_PY_CORE_CALLBACK ordinal=0 utf8_bytes=6 id_bytes=6\b'),
        re.compile(r'KODI_PY_CORE_CALLBACK ordinal=1 utf8_bytes=3 id_bytes=6\b'),
        re.compile(r'KODI_PY_CORE_PASS frozen_import=1 strict_utf8=1 callback=2 negative=2 finalize=0\b'),
        re.compile(r'KODI_PY_CORE_EXIT rc=0\b'),
    ]
    if any('KODI_PY_CORE_FAIL' in line for line in lines):
        raise ValueError('Guest/host reported failure')
    indices = []
    for pat in steps:
        found = [i for i, line in enumerate(lines) if pat.search(line)]
        if len(found) != 1:
            raise ValueError('Missing or repeated proof: ' + pat.pattern)
        indices += found
    if indices != sorted(set(indices)):
        raise ValueError('Incorrect callback or exit order')
    return len(indices)


def selftest():
    valid = ['KODI_PY_CORE_INIT version=3.11.7 (main) platform=wiiu isolated=1',
             'KODI_PY_CORE_CALLBACK ordinal=0 utf8_bytes=6 id_bytes=6',
             'KODI_PY_CORE_CALLBACK ordinal=1 utf8_bytes=3 id_bytes=6',
             'KODI_PY_CORE_PASS frozen_import=1 strict_utf8=1 callback=2 negative=2 finalize=0',
             'KODI_PY_CORE_EXIT rc=0']
    assert verify(valid, 'wiiu') == 5
    for bad in (valid[:-1], valid + [valid[1]], valid + ['KODI_PY_CORE_FAIL finalize'],
                [valid[0], valid[2], valid[1], *valid[3:]], [valid[0].replace('wiiu', 'linux'), *valid[1:]],
                [valid[0].replace('3.11.7', '3.12.0'), *valid[1:]]):
        try: verify(bad, 'wiiu')
        except ValueError: continue
        raise AssertionError('Accepted malformed evidence')
    print('KODI_PY_CORE_ORACLE_SELFTEST_PASS')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--selftest', action='store_true')
    p.add_argument('--platform', choices=('linux', 'wiiu'))
    p.add_argument('--log', type=Path)
    a = p.parse_args()
    if a.selftest: selftest()
    else:
        if not a.log or not a.platform: p.error('--log e --platform richiesti')
        print('KODI_PY_CORE_ORACLE_PASS markers=' + str(verify(a.log.read_text(errors='replace').splitlines(), a.platform)))
