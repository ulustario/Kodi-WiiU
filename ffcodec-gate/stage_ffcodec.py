#!/usr/bin/env python3
"""Materializzazione stretta di un decoder originale su FFmpeg 6.0.1."""
from pathlib import Path
import argparse

def replace_once(data,old,new):
    if data.count(old)!=1:
        raise ValueError(f"anchor FFmpeg cambiato: {old}")
    return data.replace(old,new,1)

def transforms(config,make,allcodecs):
    config=replace_once(config,'h264_v4l2m2m_decoder_select="h264_mp4toannexb_bsf"',
        'h264_v4l2m2m_decoder_select="h264_mp4toannexb_bsf"\nh264_wiiu_decoder_select="h264_mp4toannexb_bsf"')
    make=replace_once(make,'OBJS-$(CONFIG_H264_V4L2M2M_DECODER)    += v4l2_m2m_dec.o',
        'OBJS-$(CONFIG_H264_V4L2M2M_DECODER)    += v4l2_m2m_dec.o\nOBJS-$(CONFIG_H264_WIIU_DECODER)       += h264_wiiu.o')
    allcodecs=replace_once(allcodecs,'extern const FFCodec ff_h264_v4l2m2m_decoder;',
        'extern const FFCodec ff_h264_v4l2m2m_decoder;\nextern const FFCodec ff_h264_wiiu_decoder;')
    return config,make,allcodecs

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    args=parser.parse_args()
    stage=args.source
    root=Path(__file__).resolve().parent
    fs=[stage/"configure",stage/"libavcodec/Makefile",stage/"libavcodec/allcodecs.c"]
    contents=transforms(*(f.read_text() for f in fs))
    dest=stage/"libavcodec/h264_wiiu.c"
    header=stage/"libavcodec/wiiu_annexb_sps.h"
    if dest.exists() or header.exists():
        raise ValueError("sorgente FFmpeg non pulito")
    for f,content in zip(fs,contents): f.write_text(content)
    dest.write_bytes((root/"source/h264_wiiu.c").read_bytes())
    header.write_bytes((root.parent/"h264-gate/source/annexb_sps.h").read_bytes())
    print("KODI_WIIU_FFCODEC_SOURCE_STAGE_PASS")
if __name__=="__main__":
    main()
