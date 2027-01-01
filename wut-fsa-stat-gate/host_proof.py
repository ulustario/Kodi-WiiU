#!/usr/bin/env python3
"""Exercise exact old/new source assignment against real host struct stat with UBSan."""
import argparse
from pathlib import Path
import subprocess


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);a=p.parse_args();out=a.out.resolve()
    old=(out/'stat-original-assignment.txt').read_text();new=(out/'stat-corrected-assignment.txt').read_text()
    # Deliberately test only this arithmetic using actual struct stat, not
    # pretend CafeOS metadata or claim a native filesystem implementation.
    src='''#include <sys/stat.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
static long long old_blocks(uint32_t size){struct stat st{};auto *posStat=&st;posStat->st_size=size;posStat->st_blksize=512;
'''+old+'''return st.st_blocks;}
static long long new_blocks(uint32_t size){struct stat st{};auto *posStat=&st;posStat->st_size=size;posStat->st_blksize=512;
'''+new+'''if(st.st_size!=size || st.st_blksize!=512){return -1;}
return st.st_blocks;}
int main(int argc,char** argv){
 if(argc==2 && std::strcmp(argv[1],"old-zero")==0){volatile uint32_t zero=0;std::printf("%lld\\n",old_blocks(zero));return 0;}
 if(old_blocks(10061)!=1 || old_blocks(8)!=64)return 1;
 std::puts("KODI_WUT_STAT_HOST_OLD_OBSERVED sample=1 written8=64");
 const uint32_t sizes[]={0,1,8,511,512,513,10061,UINT32_MAX};
 const long long expect[]={0,1,1,1,1,2,20,8388608};
 for(unsigned i=0;i<sizeof(sizes)/sizeof(sizes[0]);i++){auto got=new_blocks(sizes[i]);if(got!=expect[i])return 2;}
 std::puts("KODI_WUT_STAT_HOST_FIXED_PASS zero=0 sample=20 written8=1 max=8388608 cases=8");return 0;
}
'''
    (out/'host-assignment.cpp').write_text(src);binary=out/'host-assignment'
    subprocess.run(['c++','-std=c++17','-O1','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all',str(out/'host-assignment.cpp'),'-o',str(binary)],check=True)
    positive=subprocess.run([str(binary)],text=True,capture_output=True,check=True)
    assert positive.stdout.splitlines()==['KODI_WUT_STAT_HOST_OLD_OBSERVED sample=1 written8=64','KODI_WUT_STAT_HOST_FIXED_PASS zero=0 sample=20 written8=1 max=8388608 cases=8']
    negative=subprocess.run([str(binary),'old-zero'],text=True,capture_output=True)
    if negative.returncode==0 or 'division by zero' not in negative.stderr:raise ValueError('Expected original UBSan division by zero')
    (out/'host-proof.log').write_text(positive.stdout);(out/'host-old-zero.log').write_text(negative.stderr)
    print(positive.stdout,end='');print('KODI_WUT_STAT_HOST_OLD_ZERO_UBSAN_PASS')

if __name__=='__main__':main()
