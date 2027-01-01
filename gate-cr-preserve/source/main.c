/* SPDX-License-Identifier: GPL-2.0-or-later */
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <stdint.h>
extern int cr_preserve_shape(int size,int selector,uint32_t seed);
extern int cr_backward_shape(int size,volatile int *slot);
int main(void) {
 WHBProcInit();
 const int sizes[]={-1,0,5};
 const uint32_t seeds[]={0x20000000u,0x40000000u};
 OSReport("KODI_CR_PROBE_BEGIN rounds=4096 cases=12 backward=3\n");
 unsigned errors=0;
 for(unsigned i=0;i<4096;i++) {
  for(unsigned n=0;n<3;n++) for(unsigned s=0;s<2;s++) for(unsigned k=0;k<2;k++) {
   int want=sizes[n]<0?-1:sizes[n]!=0;
   int got=cr_preserve_shape(sizes[n],(int)s,seeds[k]);
   if(got!=want) {
    OSReport("KODI_CR_PROBE_FAIL phase=preserve round=%u size=%d selector=%u seed=%u got=%d want=%d\n",i,sizes[n],s,k,got,want);
    errors++;goto done;
   }
  }
  for(unsigned n=0;n<3;n++) {
   volatile int slot=-999;
   int want=sizes[n]?77:0;
   int got=cr_backward_shape(sizes[n],&slot);
   if(got!=want||slot!=want){
    OSReport("KODI_CR_PROBE_FAIL phase=backward round=%u size=%d got=%d slot=%d want=%d\n",i,sizes[n],got,slot,want);
    errors++;goto done;
   }
  }
  if(i==0||i==63||i==1023||i==4095)
   OSReport("KODI_CR_PROBE_CHECK rounds=%u preserve=%u backward=%u\n",i+1,12*(i+1),3*(i+1));
 }
done:
 WHBProcShutdown();
 OSReport("KODI_CR_PROBE_%s rc=%u\n",errors?"ERROR":"PASS",errors?1u:0u);
 return errors?1:0;
}
