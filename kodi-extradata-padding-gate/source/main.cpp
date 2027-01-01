/* Differential same original and one-line corrected FFmpegExtraData padding. */
#include "kodi_extradata_original.h"
extern "C" {
#include <libavcodec/defs.h>
#include <libavutil/avutil.h>
}
#include <array>
#include <cstdio>
#include <cstring>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
#define SAY_STATUS(...) OSReport(__VA_ARGS__)
#else
#define SAY_STATUS(...) std::printf(__VA_ARGS__)
#endif
#if !defined(PADDING_CORRECTED)
#error "Select original or corrected explicitly"
#endif
namespace {
bool zero_padding(const FFmpegExtraData& value)
{
  if(!value.GetData())return false;
  for(size_t i=0;i<AV_INPUT_BUFFER_PADDING_SIZE;++i)if(value.GetData()[value.GetSize()+i]!=0)return false;
  return true;
}
bool gate()
{
  if(avutil_version()!=LIBAVUTIL_VERSION_INT||std::strncmp(av_version_info(),"6.0.1",5)!=0)return false;
  std::array<uint8_t,96> oldBytes,newBytes;
  for(size_t i=0;i<oldBytes.size();++i){oldBytes[i]=static_cast<uint8_t>(i+1);newBytes[i]=static_cast<uint8_t>(i+101);}
  unsigned cases=0,shrinks=0,stale=0,payload=0,reuse=0;
  for(size_t old=1;old<=oldBytes.size();++old)
    for(size_t next=1;next<=newBytes.size();++next)
    {
      FFmpegExtraData dst(oldBytes.data(),old),src(newBytes.data(),next);
      const auto address=reinterpret_cast<std::uintptr_t>(dst.GetData());
      dst=src;
      ++cases;
      if(dst.GetSize()==next&&dst==src&&std::memcmp(dst.GetData(),newBytes.data(),next)==0)++payload;
      if((reinterpret_cast<std::uintptr_t>(dst.GetData())==address)==(next<=old))++reuse;
      const bool zero=zero_padding(dst);
      if(next<old){++shrinks;if(!zero)++stale;}
      else if(!zero)return false;
      if(!zero_padding(src))return false;
    }
  if(cases!=9216||shrinks!=4560||payload!=cases||reuse!=cases||stale!=(PADDING_CORRECTED?0:4560))return false;
  SAY_STATUS("KODI_WIIU_EXTRADATA_PADDING_MATRIX variant=%s cases=%u shrinks=%u stale=%u payload=%u reuse=%u\n",PADDING_CORRECTED?"corrected":"original",cases,shrinks,stale,payload,reuse);
  // Repeated successive shrinks and then growth: padding stays consistently clear only in corrected version.
  FFmpegExtraData d(oldBytes.data(),96);
  for(size_t next=95;next>0;--next)
  {
    FFmpegExtraData src(newBytes.data(),next);
    d=src;
    if(d!=src||zero_padding(d)!=(PADDING_CORRECTED!=0))return false;
  }
  FFmpegExtraData larger(newBytes.data(),96);d=larger;
  if(d!=larger||!zero_padding(d))return false;
  SAY_STATUS("KODI_WIIU_EXTRADATA_PADDING_SEQUENCE variant=%s successive_shrink=95 growth_zero=1 payload=1\n",PADDING_CORRECTED?"corrected":"original");
  return true;
}
}
int main()
{
  #if defined(__WIIU__)
  WHBProcInit();
  #endif
  bool ok=gate();
  SAY_STATUS("KODI_WIIU_EXTRADATA_PADDING_%s variant=%s rc=%d\n",ok?"PASS":"FAIL",PADDING_CORRECTED?"corrected":"original",ok?0:1);
  #if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  #endif
  return ok?0:1;
}
