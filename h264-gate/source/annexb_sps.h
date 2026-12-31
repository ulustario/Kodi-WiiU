#ifndef KODI_WIIU_ANNEXB_SPS_H
#define KODI_WIIU_ANNEXB_SPS_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// Indice del prefisso (3/4 byte) e del relativo header NAL.
// Il chiamante passa solo una AU completa della fixture.
static inline bool AnnexBNextNal(const uint8_t *data,size_t len,size_t from,
                                 size_t *start,size_t *header)
{
    if(!data || !start || !header || from>=len) return false;
    for(size_t i=from;len-i>=4;++i) {
        if(data[i] || data[i+1]) continue;
        size_t prefix=0;
        if(data[i+2]==1) prefix=3;
        else if(data[i+2]==0 && data[i+3]==1) prefix=4;
        if(prefix && len-i>prefix) {
            *start=i;
            *header=i+prefix;
            return true;
        }
    }
    return false;
}

// Restituisce prefisso + header + EBSP di un solo SPS. Per questa
// fixture richiede il prefisso NAL successivo, non ipotizza la fine SPS.
static inline bool AnnexBFindSps(const uint8_t *data,size_t len,
                                 size_t *offset,size_t *length)
{
    if(!offset || !length) return false;
    size_t from=0,start=0,header=0;
    while(AnnexBNextNal(data,len,from,&start,&header)) {
        if((data[header]&0x1f)==7 && !(data[header]&0x80)) {
            size_t end=0,next_header=0;
            if(!AnnexBNextNal(data,len,header+1,&end,&next_header) ||
               end-header<2)
                return false;
            *offset=start;
            *length=end-start;
            return true;
        }
        from=header+1;
    }
    return false;
}
#endif
