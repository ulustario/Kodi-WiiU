#include <assert.h>
#include <stdio.h>
#include "annexb_sps.h"
#include "fixture_h264.h"

int main(void)
{
    size_t off=0,len=0;
    assert(AnnexBFindSps(fixture_h264,419,&off,&len));
    assert(off==6 && len==25);
    for(size_t n=0;n<36;++n)
        assert(!AnnexBFindSps(fixture_h264,n,&off,&len));
    const uint8_t three[]={0,0,1,7,0x80,0,0,1,8,0x80};
    assert(AnnexBFindSps(three,sizeof(three),&off,&len));
    assert(off==0 && len==5);
    const uint8_t wrong[]={0,0,1,0x87,0x80,0,0,1,8,0x80};
    assert(!AnnexBFindSps(wrong,sizeof(wrong),&off,&len));
    assert(!AnnexBFindSps(NULL,0,&off,&len));
    puts("KODI_WIIU_H264_SPS_HOST_PASS offset=6 length=25");
}
