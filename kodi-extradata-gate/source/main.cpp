/* Classe FFmpegExtraData originale; dati sintetici e allocator libavutil reale. */
#include "kodi_extradata_original.h"
extern "C" {
#include <libavcodec/defs.h>
#include <libavutil/avutil.h>
#include <libavutil/mem.h>
}
#include <array>
#include <cstdio>
#include <cstring>
#include <utility>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
#define SAY(s) OSReport("%s\n",s)
#define SAY_STATUS(...) OSReport(__VA_ARGS__)
#else
#define SAY(s) std::puts(s)
#define SAY_STATUS(...) std::printf(__VA_ARGS__)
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
  FFmpegExtraData empty;
  if(empty||empty.GetData()||empty.GetSize()!=0||empty.TakeData()!=nullptr)return false;
  FFmpegExtraData zero(0);
  if(zero||!zero.GetData()||zero.GetSize()!=0||zero!=empty||!zero_padding(zero))return false;
  SAY("KODI_WIIU_EXTRADATA_EMPTY actual_ffmpeg601=1 default_null=1 zero_size_allocated=1 equal_empty=1 zero_padding=1");
  std::array<uint8_t,96> bytes;
  for(size_t i=0;i<bytes.size();++i)bytes[i]=static_cast<uint8_t>(i+1);
  FFmpegExtraData original(bytes.data(),bytes.size()),copy(original);
  if(!original||!copy||copy!=original||copy.GetData()==original.GetData()||!zero_padding(original)||!zero_padding(copy))return false;
  copy.GetData()[0]=200;
  if(copy==original||original.GetData()[0]!=1||copy.GetSize()!=bytes.size())return false;
  SAY("KODI_WIIU_EXTRADATA_COPY deep_copy=1 independent_mutation=1 equality=1 initial_padding_zero=1");
  const auto* oldcopy=copy.GetData();
  FFmpegExtraData moved(std::move(copy));
  if(copy||copy.GetData()||copy.GetSize()!=0||moved.GetData()!=oldcopy)return false;
  FFmpegExtraData target(bytes.data(),4);
  const auto* oldtarget=target.GetData();
  target=std::move(moved);
  if(target.GetData()!=oldcopy||target.GetSize()!=96||moved.GetData()!=oldtarget||moved.GetSize()!=4)return false;
  auto& alias=target;target=std::move(alias);
  if(target.GetData()!=oldcopy||target.GetSize()!=96)return false;
  SAY("KODI_WIIU_EXTRADATA_MOVE constructor_source_empty=1 original_assignment_swap=1 self_move_preserved=1");
  FFmpegExtraData small(bytes.data(),12);
  auto* reused=original.GetData();original=small;
  if(original.GetData()!=reused||original.GetSize()!=12||original!=small||!zero_padding(small))return false;
  // Il buffer aveva 96 byte di payload: i 64 byte dopo il nuovo size sono
  // ancora nell'allocazione originale e non sono stati azzerati dall'assegnazione.
  if(std::memcmp(original.GetData()+12,bytes.data()+12,AV_INPUT_BUFFER_PADDING_SIZE)!=0||zero_padding(original))return false;
  FFmpegExtraData fresh(small);
  if(!zero_padding(fresh)||fresh!=original)return false;
  const auto old_address=reinterpret_cast<std::uintptr_t>(reused);
  FFmpegExtraData bigger(bytes.data(),48);original=bigger;
  if(reinterpret_cast<std::uintptr_t>(original.GetData())==old_address||original!=bigger||!zero_padding(original))return false;
  SAY("KODI_WIIU_EXTRADATA_ORIGINAL shrink_reuses=1 stale_padding_observed=1 fresh_copy_zero=1 growing_realloc_zero=1");
  const auto* owned=target.GetData();auto size=target.GetSize();auto* taken=target.TakeData();
  if(taken!=owned||size!=96||target||target.GetData()||target.GetSize()!=0||target.TakeData()!=nullptr){av_free(taken);return false;}
  const bool valid=taken[0]==200;av_free(taken);if(!valid)return false;
  moved=empty;
  if(moved||moved.GetSize()!=0||moved!=empty||!moved.GetData()||!zero_padding(moved))return false;
  SAY("KODI_WIIU_EXTRADATA_TAKE pointer_transferred=1 source_reset=1 repeated_null=1 caller_free=1 original_empty_copy=1");
  return true;
}
}
int main()
{
  #if defined(__WIIU__)
  WHBProcInit();
  #endif
  const bool ok=gate();
  SAY_STATUS("KODI_WIIU_EXTRADATA_%s rc=%d (original FFmpegExtraData ownership)\n",ok?"PASS":"FAIL",ok?0:1);
  #if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  #endif
  return ok?0:1;
}
