#!/usr/bin/env python3
"""Exact narrow WUT v1.9.2 stat logical-block estimate correction."""
import argparse
import difflib
import hashlib
from pathlib import Path

PIN='0e216c360a305f2fa9ff7eca948132204bfc13ae'
UNIT='libraries/wutdevoptab/devoptab_fsa_utils.cpp'
FILES={UNIT:'4c0ecbe4d60008bb803ce1d89e80b0c7cbe0c0d867cc00a167d739d6eace7b55',
       'libraries/wutdevoptab/devoptab_fsa.h':'d071a79e8f76dbec738b735a139994dd7fd1d1e3d7937e32240fd79aca8ba96d',
       'libraries/wutdevoptab/MutexWrapper.h':'2ed926d8ccbf5506c2cc40bb111436711c54c56b116060940787ea3a242a1e43',
       'libraries/wutnewlib/wut_clock.h':'8aa672b552a2137b36120fe6b306a961b509fdfb96191fbc6021d307be8f2749',
       'include/coreinit/filesystem.h':'c053b5deeedea89df7be217bda1f24ecfb87df02e97531b88c1ac5138bda0617',
       'include/coreinit/filesystem_fsa.h':'063236668a6d1c721fe83cd15b0dab87f3f281cbc248aaee434ece5ffa1223dd',
       'LICENSE.txt':'61b4a8df7082243224f15eb3d7f799aa0c71d774de6d7db879a43cef4e579d64'}
OLD=b'   posStat->st_blocks  = (posStat->st_size + posStat->st_blksize - 1) / posStat->st_size;\n'
NEW=b'   // Logical-size estimate only: actual allocation metadata is not reliably available.\n   posStat->st_blocks  = posStat->st_size / 512 + (posStat->st_size % 512 != 0);\n'


def sha(data):return hashlib.sha256(data).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('stage',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    a.stage.mkdir(parents=True,exist_ok=False);a.out.mkdir(parents=True,exist_ok=True)
    proof=['source='+PIN]
    for path,digest in FILES.items():
        data=(a.source/path).read_bytes()
        if sha(data)!=digest:raise ValueError('Pinned source differs: '+path)
        proof.append(f'{digest}  {path}')
        if path==UNIT:
            if data.count(OLD)!=1:raise ValueError('Original assignment not unique')
            changed=data.replace(OLD,NEW)
            if changed.count(NEW)!=1 or changed.replace(NEW,OLD)!=data:raise ValueError('Unexpected source delta')
            (a.out/'stat-original-assignment.txt').write_bytes(OLD)
            (a.out/'stat-corrected-assignment.txt').write_bytes(NEW)
            diff=''.join(difflib.unified_diff(data.decode().splitlines(keepends=True),changed.decode().splitlines(keepends=True),fromfile='a/'+path,tofile='b/'+path))
            (a.out/'wut-stat.patch').write_text(diff)
            data=changed;proof.append('patched_unit_sha256='+sha(data))
        dst=a.stage/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
    (a.out/'source-proof.txt').write_text('\n'.join(proof)+'\n')
    (a.out/'WUT-LICENSE.txt').write_bytes((a.source/'LICENSE.txt').read_bytes())
    print('KODI_WUT_STAT_SOURCE_PASS changed_units=1 old_assignment=1 all_other_bytes=1')

if __name__=='__main__':main()
