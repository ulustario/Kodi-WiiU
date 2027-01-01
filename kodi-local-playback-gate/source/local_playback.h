// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
namespace kodi_local_playback {
enum class PixelFormat { YUV420P };
enum class PresentDecision { Continue, Stop, Failed };
enum class PlaybackStatus { Complete, Stopped, Error };
// Prestito sincrono: i puntatori sono validi solo durante Presenter; copiarli non trattiene AVFrame.
// Matrice originale Kodi GL column-major, passare a glUniformMatrix4fv con transpose=false.
struct DecodedFrameView {
 unsigned index;
 int width,height;
 PixelFormat format;
 const uint8_t* plane[3];
 int stride[3];
 int64_t pts_us,duration_us;
 int source_color_space;
 bool full_range;
 uint32_t crc[3];
 float yuv_to_rgb[16];
};
using Presenter=PresentDecision(*)(void*,const DecodedFrameView&);
struct PlaybackResult {
 PlaybackStatus status=PlaybackStatus::Error;
 unsigned decoded=0,presented=0,reused=0;
 bool held_after_decoder_close=false,pool_released=false;
 int ffmpeg_rc=0;
};
// Solo fixture MP4 sintetica locale immutabile, software H264 (no file arbitrari/rete/HW/audio).
// Stop non presenta il frame corrente né altri; svuota il breve fixture e libera tutte le reference.
PlaybackResult PlayFixture(Presenter callback,void* context);
}
