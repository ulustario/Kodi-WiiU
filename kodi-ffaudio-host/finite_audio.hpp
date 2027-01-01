#pragma once
#include <cstddef>
#include <cstdint>
#include <vector>
namespace kodiwiiu::audioff {
enum class Codec { none,aac,pcm_le,pcm_be };
struct DecodedAudio {
  Codec codec{Codec::none};
  unsigned rate{},channels{},frames{},packets{},decoded_blocks{};
  std::int64_t first_pts_samples{},last_end_samples{};
  std::vector<std::int16_t> pcm;
};
// Bounded in-memory standalone MOV/MP4 audio-only diagnostic. Native stereo
// 48 kHz only; AAC FLTP quantization or exact native S16 copy, no resampling.
// No network, no file open, no fallback on missing PTS or incomplete drain.
// Future mixed audio/video demux must share the same AVFormatContext.
bool decode_audio_mp4(const std::uint8_t* bytes,std::size_t size,DecodedAudio& out);
}
