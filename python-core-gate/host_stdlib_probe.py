#!/usr/bin/env python3
"""Actual host CPython stdlib only. The Kodi sample is parsed/compiled, never mocked."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import threading
import xml.etree.ElementTree as ET
import zipfile
import zlib


def run(sample, work):
    assert sys.version_info[:3] == (3, 11, 7)
    data = {'labels': ['caffè', '緑'], 'size': 2}
    encoded = json.dumps(data, ensure_ascii=False, sort_keys=True).encode('utf-8')
    assert json.loads(encoded) == data
    manifest = (sample/'addon.xml').read_bytes()
    root = ET.fromstring(manifest)
    assert root.attrib['id'] == 'plugin.video.wiiu.offlineprobe'
    assert root.find('./requires/import').attrib == {'addon': 'xbmc.python', 'version': '3.0.1'}
    assert root.find('./extension').attrib['library'] == 'default.py'
    compile((sample/'default.py').read_bytes(), 'synthetic/default.py', 'exec', dont_inherit=True)
    compressed = zlib.compress(encoded)
    assert zlib.decompress(compressed) == encoded
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('metadata.json', encoded)
        z.writestr('addon.xml', manifest)
    with zipfile.ZipFile(archive) as z:
        assert z.read('metadata.json') == encoded and z.read('addon.xml') == manifest
    assert struct.unpack('<I', struct.pack('<I', 0x12345678))[0] == 0x12345678
    work.mkdir(parents=True, exist_ok=True)
    path = work/'metadata.json'
    with path.open('xb') as f: f.write(encoded)
    assert path.read_bytes() == encoded
    path.unlink()
    results = []
    t = threading.Thread(target=lambda:results.append(hashlib.sha256(encoded).hexdigest()))
    t.start(); t.join(5)
    assert not t.is_alive() and results == [hashlib.sha256(encoded).hexdigest()]
    try:
        import sqlite3
    except ImportError as e:
        print('KODI_PY_STDLIB_HOST_SQLITE_UNAVAILABLE', type(e).__name__)
    else:
        with sqlite3.connect(':memory:') as db:
            db.execute('create table listing(label text)')
            db.executemany('insert into listing values (?)', [(x,) for x in data['labels']])
            assert db.execute('select label from listing order by rowid').fetchall() == [(x,) for x in data['labels']]
        print('KODI_PY_STDLIB_HOST_SQLITE_PASS', sqlite3.sqlite_version)
    print('KODI_PY_STDLIB_HOST_PASS json=1 xml=1 zip=1 zlib=1 struct=1 filesystem=1 thread=1 sample_syntax=1 kodi_api=0')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sample', type=Path)
    p.add_argument('work', type=Path)
    a = p.parse_args(); run(a.sample, a.work)
