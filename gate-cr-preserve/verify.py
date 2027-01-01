#!/usr/bin/env python3
"""Verify actual linked opcodes, not an assembly source string."""
import re,sys
from pathlib import Path
out=Path(sys.argv[1])
s=(out/"disasm.txt").read_text()
def body(name):
 m=re.search(r"^[0-9a-f]+ <"+name+r">:\s*\n(.*?)(?=\n[0-9a-f]+ <|\Z)",s,re.M|re.S)
 assert m,name
 return m.group(1)
def words(name):
 return [(int(a,16),int(re.sub(r"\s","",b),16)) for a,b in re.findall(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2}|[0-9a-f]{8})\s",body(name),re.M)]
def sequence(rows,tests):
 i=0
 for a,w in rows:
  if tests[i](a,w):i+=1
  if i==len(tests):return
 raise AssertionError(("missing sequence",i))
def exact(w):return lambda a,x:x==w
def mask(m,w):return lambda a,x:x&m==w
bl=mask(0xfc000001,0x48000001)
def backward_bne(a,w):return w>>16==0x4082 and bool(w&0x8000)
p=words("cr_preserve_shape")
sequence(p,[exact(0x7ca80120),exact(0x7c7e1b79),mask(0xffff0000,0x41800000),exact(0x2f840000),mask(0xffff0000,0x419e0000),exact(0x7d000026),bl,exact(0x7d080120),mask(0xffff0000,0x40820000),exact(0x7d200026),bl,exact(0x2f830000),exact(0x7d280120),mask(0xffff0000,0x409e0000)])
sequence(words("cr_backward_shape"),[bl,exact(0x2c1e0000),exact(0x907f0000),backward_bne])
assert "big endian" in (out/"elf.txt").read_text() and "PowerPC" in (out/"elf.txt").read_text()
raw=(out/"cr-preserve.rpx").read_bytes()
assert raw[:7]==b"\x7fELF\x01\x02\x01" and raw[16:20]==b"\xfe\x01\x00\x14"
print("KODI_CR_NATIVE_PROOF_PASS")
