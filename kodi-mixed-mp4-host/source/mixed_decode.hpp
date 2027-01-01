// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "finite_audio.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>
namespace kodiwiiu::mixed {
struct VideoFrame {
  std::int64_t pts_us{},duration_us{};
  std::array<std::uint32_t,3> crc{};
  std::vector<std::uint8_t> yuv;
};
struct Result {
  std::vector<VideoFrame> video;
  audioff::DecodedAudio audio;
  unsigned video_packets{},stream_switches{};
  bool video_drained{},audio_drained{},held_after_close{},released{};
};
// Diagnostica limitata: due tracce 320 ms H264 YUV420P96x48 + AAC/PCM
// stereo nativo 48k; un solo demuxer MOV/MP4 e nessun resampling.
// Il risultato possiede copie indipendenti, non puntatori AVFrame.
bool decode(const std::uint8_t* bytes,std::size_t size,Result& out);
}
