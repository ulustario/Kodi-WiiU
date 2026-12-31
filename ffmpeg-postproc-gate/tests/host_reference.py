#!/usr/bin/env python3
"""Riferimento indipendente scalar host; non sostituisce FFmpeg 6.0.1 PPC."""
import ctypes as C
import ctypes.util
import zlib
import os

W,H=64,48
STRIDE=(96,64,64)
WIDTH=(64,32,32)
HEIGHT=(48,24,24)
HEAD,TAIL=32,256
lib=os.environ.get("POSTPROC_HOST_LIB") or ctypes.util.find_library("postproc")
if not lib:
    raise SystemExit("libpostproc host non installata")
pp=C.CDLL(lib)
pp.postproc_version.restype=C.c_uint
pp.postproc_license.restype=C.c_char_p
pp.pp_get_context.argtypes=[C.c_int,C.c_int,C.c_int]
pp.pp_get_context.restype=C.c_void_p
pp.pp_get_mode_by_name_and_quality.argtypes=[C.c_char_p,C.c_int]
pp.pp_get_mode_by_name_and_quality.restype=C.c_void_p
pp.pp_free_context.argtypes=[C.c_void_p]
pp.pp_free_mode.argtypes=[C.c_void_p]
P=C.POINTER(C.c_uint8)
pp.pp_postprocess.argtypes=[C.POINTER(P),C.POINTER(C.c_int),C.POINTER(P),C.POINTER(C.c_int),
    C.c_int,C.c_int,C.POINTER(C.c_int8),C.c_int,C.c_void_p,C.c_void_p,C.c_int]

def sample(p,x,y,pattern):
    return 70+12*p+(10*((x//8+y//8)%2) if pattern else 0)

def scalar(mode,pattern,expected_crc,expected_changed):
    ctx=pp.pp_get_context(W,H,0x19) # PP_FORMAT_420, nessuna flag SIMD
    m=pp.pp_get_mode_by_name_and_quality(mode.encode(),6)
    if not ctx or not m:
        if ctx:pp.pp_free_context(ctx)
        if m:pp.pp_free_mode(m)
        raise ValueError("contesto/modo non disponibile")
    inputs=[]; outputs=[]
    src=(P*3)();dst=(P*3)()
    stride=(C.c_int*3)(*STRIDE)
    try:
        for i in range(3):
            n=HEAD+STRIDE[i]*HEIGHT[i]+TAIL
            x=(C.c_uint8*n)(*([0xA5]*n))
            y=(C.c_uint8*n)(*([0xCC]*n))
            for row in range(HEIGHT[i]):
                for col in range(WIDTH[i]):
                    x[HEAD+row*STRIDE[i]+col]=sample(i,col,row,pattern)
            inputs.append(x);outputs.append(y)
            src[i]=C.cast(C.byref(x,HEAD),P)
            dst[i]=C.cast(C.byref(y,HEAD),P)
        qp=(C.c_int8*64)(*([20]*64))
        pp.pp_postprocess(src,stride,dst,stride,W,H,qp,4,m,ctx,0)
        crc=[]; changed=[]
        for i,(before,after) in enumerate(zip(inputs,outputs)):
            expected=bytes(sample(i,col,row,pattern) for row in range(HEIGHT[i]) for col in range(WIDTH[i]))
            src_active=bytes(before[HEAD+row*STRIDE[i]+col] for row in range(HEIGHT[i]) for col in range(WIDTH[i]))
            dst_active=bytes(after[HEAD+row*STRIDE[i]+col] for row in range(HEIGHT[i]) for col in range(WIDTH[i]))
            assert src_active==expected
            for b,canary in ((before,0xA5),(after,0xCC)):
                assert all(x==canary for x in b[:HEAD])
                assert all(x==canary for x in b[HEAD+STRIDE[i]*HEIGHT[i]:])
                for row in range(HEIGHT[i]):
                    assert all(x==canary for x in b[HEAD+row*STRIDE[i]+WIDTH[i]:HEAD+(row+1)*STRIDE[i]])
            assert all(70+12*i<=x<=70+12*i+(10 if pattern else 0) for x in dst_active)
            crc.append(zlib.crc32(dst_active))
            changed.append(sum(x!=y for x,y in zip(expected,dst_active)))
        assert tuple(crc)==expected_crc and tuple(changed)==expected_changed,(mode,crc,changed)
        print(mode,"pattern",int(pattern),"crc",",".join(f"{x:08x}" for x in crc),"changed",changed,"guards ok")
    finally:
        pp.pp_free_mode(m)
        pp.pp_free_context(ctx)

if __name__=="__main__":
    v=pp.postproc_version()
    assert b"GPL" in pp.postproc_license()
    version=f"{v>>16}.{(v>>8)&255}.{v&255}"
    wanted=os.environ.get("POSTPROC_HOST_REQUIRED")
    if wanted:assert version==wanted,(version,wanted)
    print("host libpostproc", lib, version, "reference only")
    scalar("de",False,(0xbcfbaba1,0xeb060c07,0x91e726b8),(0,0,0))
    scalar("de",True,(0x8c53be50,0x7e5cf4ff,0x429b56ab),(3008,704,704))
    scalar("li",True,(0x81d1aa81,0xad07b908,0x60266ecd),(320,64,64))
    invalid=pp.pp_get_mode_by_name_and_quality(b"kodi_no_such_postproc",6)
    if invalid:
        pp.pp_free_mode(invalid)
        raise ValueError("modo non valido accettato")
    print("POSTPROC_HOST_REFERENCE_PASS")
