#ifndef KODI_WIIU_CODEC_STATE_DECODE_BRIDGE_H
#define KODI_WIIU_CODEC_STATE_DECODE_BRIDGE_H
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
#include <libavcodec/avcodec.h>
typedef int (*KodiPictureSink)(void *opaque, AVCodecContext *codec,
                               const AVCodecParameters *parameters,
                               AVFrame *frame,unsigned index,int64_t pending_dts);
int KodiDecodeToState(bool hw,KodiPictureSink callback,void *opaque);
#ifdef __cplusplus
}
#endif
#endif
