#ifndef KODI_WIIU_BUFFER_DECODE_BRIDGE_H
#define KODI_WIIU_BUFFER_DECODE_BRIDGE_H
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
#include <libavutil/frame.h>
typedef int (*KodiBufferSink)(void *opaque,AVFrame *frame,unsigned index);
int KodiDecodeToPool(bool hw,KodiBufferSink callback,void *opaque);
#ifdef __cplusplus
}
#endif
#endif
