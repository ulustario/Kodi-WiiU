/* CDVDStreamInfo original hint ownership; no crypto or addon instantiated. */
#include "kodi_streaminfo_original.h"
#include <cstdio>
#include <cstring>
#include <memory>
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
bool gate()
{
  CDVDStreamInfo s;
  if(s.codec!=AV_CODEC_ID_NONE||s.type!=STREAM_NONE||s.uniqueId!=-1||s.demuxerId!=-1||
     s.source!=STREAM_SOURCE_NONE||s.codecOptions||s.extradata||s.cryptoSession||s.externalInterfaces||
     s.width||s.height||s.channels||s.hdrType!=StreamHdrType::HDR_TYPE_NONE)return false;
  SAY("KODI_WIIU_STREAMINFO_DEFAULT codec_none=1 ids_default=1 no_data=1 no_crypto_addon=1");
  const uint8_t bytes[]={1,2,3,4,5,6};
  s.codec=AV_CODEC_ID_H264;s.type=STREAM_VIDEO;s.uniqueId=7;s.demuxerId=8;s.source=STREAM_SOURCE_DEMUX;
  s.flags=FLAG_DEFAULT;s.codecOptions=CODEC_FORCE_SOFTWARE;s.filename="synthetic";s.width=1920;s.height=1080;
  s.fpsrate=60000;s.fpsscale=1001;s.aspect=16.0/9.0;s.orientation=90;s.profile=100;s.level=41;s.bitdepth=10;
  s.hdrType=StreamHdrType::HDR_TYPE_HDR10;s.colorSpace=AVCOL_SPC_BT2020_NCL;s.colorRange=AVCOL_RANGE_MPEG;
  s.colorPrimaries=AVCOL_PRI_BT2020;s.colorTransferCharacteristic=AVCOL_TRC_SMPTE2084;
  s.channels=2;s.samplerate=48000;s.bitrate=192000;s.bitspersample=16;s.channellayout=3;
  s.extradata=FFmpegExtraData(bytes,sizeof(bytes));
  s.masteringMetadata=std::make_shared<AVMasteringDisplayMetadata>();
  auto& m=*s.masteringMetadata;m.has_primaries=1;m.has_luminance=1;
  for(unsigned i=0;i<3;++i)for(unsigned j=0;j<2;++j)m.display_primaries[i][j]=AVRational{1,2};
  for(unsigned i=0;i<2;++i)m.white_point[i]=AVRational{1,3};
  m.min_luminance=AVRational{1,10};m.max_luminance=AVRational{1000,1};
  s.contentLightMetadata=std::make_shared<AVContentLightMetadata>();s.contentLightMetadata->MaxCLL=1000;s.contentLightMetadata->MaxFALL=400;
  std::memset(&s.dovi,0,sizeof(s.dovi));s.dovi.dv_profile=8;s.dovi.dv_level=6;
  CDVDStreamInfo copy(s,true);
  if(!copy.Equal(s,CDVDStreamInfo::COMPARE_ALL)||copy.extradata.GetData()==s.extradata.GetData()||
     copy.masteringMetadata!=s.masteringMetadata||copy.contentLightMetadata!=s.contentLightMetadata||
     copy.orientation!=90||copy.codecOptions!=CODEC_FORCE_SOFTWARE||copy.aspect!=s.aspect||
     copy.cryptoSession||copy.externalInterfaces)return false;
  copy.extradata.GetData()[0]=99;
  if(s.extradata.GetData()[0]!=1||copy.Equal(s,CDVDStreamInfo::COMPARE_ALL)||
     !copy.Equal(s,CDVDStreamInfo::COMPARE_ID))return false;
  copy.Assign(s,true);
  CDVDStreamInfo noextra(s,false);
  if(noextra.extradata||noextra.Equal(s,CDVDStreamInfo::COMPARE_ALL)||
     !noextra.Equal(s,CDVDStreamInfo::COMPARE_ID))return false;
  noextra.Assign(s,true);if(!noextra.Equal(s,CDVDStreamInfo::COMPARE_ALL))return false;
  noextra.Assign(s,false);if(noextra.extradata||!noextra.Equal(s,CDVDStreamInfo::COMPARE_ID))return false;
  SAY("KODI_WIIU_STREAMINFO_COPY hint_fields=1 extradata_deep=1 shared_metadata=1 compare_without_extradata=1 assign_clear_data=1");
  copy.uniqueId=9;
  if(copy.Equal(s,CDVDStreamInfo::COMPARE_ALL)||!copy.Equal(s,CDVDStreamInfo::COMPARE_EXTRADATA))return false;
  copy.uniqueId=s.uniqueId;copy.demuxerId=12;
  if(copy.Equal(s,CDVDStreamInfo::COMPARE_ID)||!copy.Equal(s,CDVDStreamInfo::COMPARE_EXTRADATA))return false;
  copy.Assign(s,true);copy.orientation=180;copy.aspect=1.0;copy.source=STREAM_SOURCE_TEXT;
  copy.codecOptions=CODEC_ALLOW_FALLBACK;copy.filename="different";copy.dvd=true;
  if(!copy.Equal(s,CDVDStreamInfo::COMPARE_ALL))return false;
  copy.Assign(s,true);copy.channels=6;
  if(copy.Equal(s,CDVDStreamInfo::COMPARE_ALL))return false;
  copy.Assign(s,true);copy.colorRange=AVCOL_RANGE_JPEG;
  if(copy.Equal(s,CDVDStreamInfo::COMPARE_ALL))return false;
  SAY("KODI_WIIU_STREAMINFO_EQUAL ids_mask=1 original_ignored_fields=1 audio_difference=1 color_difference=1");
  copy.Assign(s,true);copy.masteringMetadata=std::make_shared<AVMasteringDisplayMetadata>(*s.masteringMetadata);
  copy.masteringMetadata->display_primaries[0][0]=AVRational{2,4};
  if(!copy.Equal(s,CDVDStreamInfo::COMPARE_ALL))return false;
  copy.masteringMetadata->display_primaries[0][0]=AVRational{3,4};
  if(copy.Equal(s,CDVDStreamInfo::COMPARE_ALL))return false;
  copy.Assign(s,true);copy.masteringMetadata=std::make_shared<AVMasteringDisplayMetadata>(*s.masteringMetadata);
  copy.masteringMetadata->min_luminance=AVRational{2,10};
  if(copy.Equal(s,CDVDStreamInfo::COMPARE_ALL))return false;
  copy.Assign(s,true);copy.contentLightMetadata=std::make_shared<AVContentLightMetadata>(*s.contentLightMetadata);
  copy.contentLightMetadata->MaxFALL=401;
  if(copy.Equal(s,CDVDStreamInfo::COMPARE_ALL))return false;
  copy.Assign(s,true);copy.dovi.dv_level=7;
  if(copy.Equal(s,CDVDStreamInfo::COMPARE_ALL))return false;
  copy.Assign(s,true);copy.masteringMetadata.reset();
  if(copy.Equal(s,CDVDStreamInfo::COMPARE_ALL))return false;
  SAY("KODI_WIIU_STREAMINFO_HDR rational_equivalent=1 primaries_difference=1 luminance_difference=1 light_difference=1 dovi_difference=1 null_metadata_difference=1");
  // Clear original retains demuxerId, releases own metadata references.
  copy.Assign(s,true);const auto refs=copy.masteringMetadata.use_count();
  if(refs<2)return false;
  copy.Clear();
  if(copy.demuxerId!=8||copy.uniqueId!=-1||copy.codec!=AV_CODEC_ID_NONE||copy.extradata||
     copy.masteringMetadata||copy.contentLightMetadata||s.masteringMetadata.use_count()!=refs-1||
     copy.cryptoSession||copy.externalInterfaces||copy.width||copy.channels||copy.codecOptions||copy.orientation)return false;
  copy=s;auto& self=copy;copy=self;
  if(!copy.Equal(s,CDVDStreamInfo::COMPARE_ALL)||copy.cryptoSession||copy.externalInterfaces)return false;
  SAY("KODI_WIIU_STREAMINFO_CLEAR original_demuxerid_retained=1 ref_released=1 fields_reset=1 self_assign=1 null_crypto_only=1");
  return true;
}
}
int main()
{
  #if defined(__WIIU__)
  WHBProcInit();
  #endif
  const bool ok=gate();
  SAY_STATUS("KODI_WIIU_STREAMINFO_%s rc=%d (original hint-to-hint ownership)\n",ok?"PASS":"FAIL",ok?0:1);
  #if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  #endif
  return ok?0:1;
}
