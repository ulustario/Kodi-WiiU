/* Matrice differenziale per il solo ramo UTF8 F0 di Kodi. */
#include "utils/Utf8Utils.h"
#include <cstdio>
#include <string>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
#define REPORT OSReport
#else
#define REPORT std::printf
#endif
#if defined(UTF8_ORIGINAL)
constexpr bool original=true;
#else
constexpr bool original=false;
#endif
int run()
{
  unsigned accepted=0,false_positive=0,false_negative=0;
  bool consistent=true;
  for(unsigned second=0x80;second<=0xbf;++second)
    for(unsigned third=0x80;third<=0xbf;++third)
    {
      const std::string input{char(0xf0),char(second),char(third),char(0x80)};
      const bool valid=CUtf8Utils::isValidUtf8(input);
      const bool expected=second>=0x90; // Unicode scalar U+10000..U+3FFFF, RFC 3629.
      const bool expected_original=second<=0x9f&&third>=0x90;
      if(valid)++accepted;
      if(valid&&!expected)++false_positive;
      if(!valid&&expected)++false_negative;
      if(valid!=(original?expected_original:expected))consistent=false;
    }
  const unsigned expect_accepted=original?1536:3072;
  const unsigned expect_fp=original?768:0;
  const unsigned expect_fn=original?2304:0;
  if(!consistent||accepted!=expect_accepted||false_positive!=expect_fp||false_negative!=expect_fn)return 1;
  REPORT("KODI_WIIU_UTF8_F0_MATRIX variant=%s cases=4096 accepted=%u false_positive=%u false_negative=%u\n",original?"original":"corrected",accepted,false_positive,false_negative);
  const std::string emoji="\xf0\x9f\x8e\xae",overlong="\xf0\x80\x90\x80",max_f0="\xf0\xbf\xbf\xbf";
  const std::string invalid_truncated="\xf0\x90\x80",invalid_surrogate="\xed\xa0\x80",invalid_too_high="\xf4\x90\x80\x80";
  const std::string min_f1="\xf1\x80\x80\x80",max_scalar="\xf4\x8f\xbf\xbf";
  if(CUtf8Utils::isValidUtf8(emoji)!=!original||CUtf8Utils::isValidUtf8(overlong)!=original||
     CUtf8Utils::isValidUtf8(max_f0)!=!original||
     CUtf8Utils::isValidUtf8(invalid_truncated)||CUtf8Utils::isValidUtf8(invalid_surrogate)||CUtf8Utils::isValidUtf8(invalid_too_high)||
     !CUtf8Utils::isValidUtf8(min_f1)||!CUtf8Utils::isValidUtf8(max_scalar))return 1;
  REPORT("KODI_WIIU_UTF8_F0_BOUNDARIES variant=%s emoji_valid=%d overlong_valid=%d max_f0_valid=%d truncated_rejected=1 surrogate_rejected=1 too_high_rejected=1 min_f1_valid=1 max_scalar_valid=1\n",original?"original":"corrected",!original,original,!original);
  REPORT("KODI_WIIU_UTF8_F0_PASS variant=%s rc=0\n",original?"original":"corrected");
  return 0;
}

int main()
{
#if defined(__WIIU__)
  WHBProcInit();
#endif
  const int rc=run();
#if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
#endif
  return rc;
}
