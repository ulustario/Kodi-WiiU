#!/usr/bin/env python3
"""Frozen exact CPython offline XML dependency subset, not Kodi API."""
import argparse
import hashlib
import json
import marshal
from pathlib import Path
import sys

VERSION=(3,11,7)
NAMES=('encodings','encodings.aliases','encodings.utf_8','encodings.ascii','encodings.latin_1',
       'types','enum','operator','functools','collections','collections.abc','copyreg','keyword','reprlib',
       're','re._casefix','re._compiler','re._constants','re._parser','_weakrefset',
       'contextlib','copy','warnings','weakref','xml','xml.etree','xml.etree.ElementPath','xml.etree.ElementTree')
PACKAGES={'encodings','collections','re','xml','xml.etree'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('probe',type=Path);p.add_argument('out',type=Path);p.add_argument('manifest',type=Path);a=p.parse_args()
    if sys.version_info[:3]!=VERSION or sys.implementation.name!='cpython':raise SystemExit('Exact CPython 3.11.7 host compiler required')
    entries=[];proof=[];output=['/* Generated from exact CPython source; do not edit. */']
    for i,name in enumerate((*NAMES,'kodi_wiiu_xml_probe')):
        pkg=name in PACKAGES
        rel='Lib/'+name.replace('.','/')+('/__init__.py' if pkg else '.py')
        path=a.source/rel if name in NAMES else a.probe
        if name not in NAMES:rel='synthetic/xml_probe.py'
        data=path.read_bytes();code=marshal.dumps(compile(data,'<frozen '+name+'>','exec',dont_inherit=True,optimize=0))
        output.append(f'static const unsigned char frozen_{i}[] = {{')
        for start in range(0,len(code),20):output.append('  '+','.join(str(x) for x in code[start:start+20])+',')
        output.append('};');entries.append(f'  {{"{name}", frozen_{i}, {len(code)}, {int(pkg)}, NULL}},')
        proof.append(dict(module=name,source=rel,source_sha256=hashlib.sha256(data).hexdigest(),marshal_sha256=hashlib.sha256(code).hexdigest(),size=len(code),package=pkg))
    output+=['static const struct _frozen probe_frozen[] = {',*entries,'  {NULL, NULL, 0, 0, NULL}','};','']
    a.out.write_text('\n'.join(output),encoding='ascii');a.manifest.write_text(json.dumps({'version':'3.11.7','modules':proof},indent=2)+'\n')

if __name__=='__main__':main()
