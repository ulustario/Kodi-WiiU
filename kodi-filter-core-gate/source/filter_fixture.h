#ifndef KODI_WIIU_FILTER_CORE_FIXTURE_H
#define KODI_WIIU_FILTER_CORE_FIXTURE_H
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#include <libavutil/frame.h>
enum { KODI_FILTER_W=32,KODI_FILTER_H=24 };
AVFrame* KodiFilterFixture(int64_t pts,bool constant,bool interlaced);
bool KodiFilterValidatePlanar(const AVFrame* f,int w,int h,bool constant,unsigned transform);
bool KodiFilterValidateNV12(const AVFrame* f);
#ifdef __cplusplus
}
#endif
#endif
