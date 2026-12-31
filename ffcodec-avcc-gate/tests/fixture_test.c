#include <assert.h>
#include <stdio.h>
#include "avcc_fixture.h"
int main(void)
{
    uint8_t config[AVCC_CONFIG_CAP],au[AVCC_PACKET_CAP];
    size_t c=make_avcc_config(config,sizeof(config));
    assert(c==37 && config[0]==1 && config[1]==66 && config[2]==0xc0 &&
           config[3]==10 && config[4]==0xff && config[5]==0xe1 &&
           config[6]==0 && config[7]==21 && config[29]==1 &&
           config[30]==0 && config[31]==5);
    assert(!make_avcc_config(config,c-1));
    for(unsigned i=0;i<FIXTURE_FRAMES;++i) {
        size_t n=make_avcc_au(i,au,sizeof(au));
        assert(n>0 && au[0]==0 && au[1]==0 && au[2]==0 && au[3]==2 &&
               (au[4]&31)==9 && (au[10]&31)==5);
        assert(!make_avcc_au(i,au,n-1));
    }
    assert(!make_avcc_au(FIXTURE_FRAMES,au,sizeof(au)));
    puts("KODI_WIIU_AVCC_FIXTURE_HOST_PASS config=37 packets=8");
}
