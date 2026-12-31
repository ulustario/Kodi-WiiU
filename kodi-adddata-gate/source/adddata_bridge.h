#ifndef KODI_WIIU_ADDDATA_BRIDGE_H
#define KODI_WIIU_ADDDATA_BRIDGE_H
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
#include <libavcodec/avcodec.h>
typedef int (*KodiAddBegin)(void*,AVCodecContext*,const AVCodecParameters*);
typedef int (*KodiAddPacket)(void*,const AVPacket*,AVRational,unsigned,unsigned);
typedef int (*KodiAddFinish)(void*,unsigned);
int KodiDriveOriginalAddData(bool hw,void* opaque,KodiAddBegin begin,KodiAddPacket packet,KodiAddFinish finish);
#ifdef __cplusplus
}
#endif
#endif
