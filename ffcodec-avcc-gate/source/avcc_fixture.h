/* Conversione della sola fixture sintetica originale Annex B -> AVCC. */
#ifndef KODI_WIIU_AVCC_FIXTURE_H
#define KODI_WIIU_AVCC_FIXTURE_H
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include "fixture_h264.h"
#include "annexb_sps.h"

enum { AVCC_CONFIG_CAP=128, AVCC_PACKET_CAP=2048 };
static const size_t au_offsets[]={0,419,1332,2408,3676,4977,6383,7916,9590};
typedef struct { const uint8_t *p; size_t len; } Nal;
static inline bool split_nals(const uint8_t *data,size_t size,Nal *nals,
                              unsigned count)
{
    size_t start=0,header=0;
    if(!AnnexBNextNal(data,size,0,&start,&header) || start!=0) return false;
    for(unsigned i=0;i<count;++i) {
        size_t next=0,next_header=0;
        bool more=AnnexBNextNal(data,size,header+1,&next,&next_header);
        if(more!=(i+1<count)) return false;
        size_t end=more?next:size;
        if(end<=header || (data[header]&0x80)) return false;
        nals[i]=(Nal){data+header,end-header};
        header=next_header;
    }
    return true;
}
static inline bool source_au(unsigned index,Nal nals[4])
{
    if(index>=FIXTURE_FRAMES) return false;
    size_t pos=au_offsets[index],len=au_offsets[index+1]-pos;
    if(!split_nals(fixture_h264+pos,len,nals,4)) return false;
    const unsigned type[]={9,7,8,5};
    for(unsigned i=0;i<4;++i)
        if((nals[i].p[0]&31)!=type[i]) return false;
    return true;
}
static inline bool same_nal(Nal a,Nal b)
{
    return a.len==b.len && !memcmp(a.p,b.p,a.len);
}
static inline void put_be16(uint8_t *p,size_t n)
{
    p[0]=(uint8_t)(n>>8);p[1]=(uint8_t)n;
}
static inline void put_be32(uint8_t *p,size_t n)
{
    p[0]=(uint8_t)(n>>24);p[1]=(uint8_t)(n>>16);
    p[2]=(uint8_t)(n>>8);p[3]=(uint8_t)n;
}
static inline size_t make_avcc_config(uint8_t *out,size_t cap)
{
    Nal n[4];
    if(!out || !source_au(0,n) || n[1].len<4 ||
       n[1].len>UINT16_MAX || n[2].len>UINT16_MAX) return 0;
    size_t len=11+n[1].len+n[2].len;
    if(cap<len) return 0;
    out[0]=1; // AVCDecoderConfigurationRecord version
    out[1]=n[1].p[1]; // profile/compatibility/level dall'SPS
    out[2]=n[1].p[2];
    out[3]=n[1].p[3];
    out[4]=0xff; // lengthSizeMinusOne=3, 4 byte
    out[5]=0xe1; // SPS count=1
    put_be16(out+6,n[1].len);
    memcpy(out+8,n[1].p,n[1].len);
    size_t p=8+n[1].len;
    out[p++]=1; // PPS count=1
    put_be16(out+p,n[2].len);p+=2;
    memcpy(out+p,n[2].p,n[2].len);
    return len;
}
static inline size_t make_avcc_au(unsigned index,uint8_t *out,size_t cap)
{
    Nal n[4],first[4];
    if(!out || !source_au(index,n) || !source_au(0,first) ||
       !same_nal(n[1],first[1]) || !same_nal(n[2],first[2])) return 0;
    // L'AVCC non contiene SPS/PPS in-band. Il BSF deve reinserirli.
    size_t len=8+n[0].len+n[3].len;
    if(cap<len) return 0;
    put_be32(out,n[0].len);
    memcpy(out+4,n[0].p,n[0].len);
    size_t p=4+n[0].len;
    put_be32(out+p,n[3].len);
    memcpy(out+p+4,n[3].p,n[3].len);
    return len;
}
#endif
