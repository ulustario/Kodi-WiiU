#pragma once
#include "pcm_clock.hpp"
namespace kodiwiiu {
struct AudioSnapshot {
  pcm::State state;
  unsigned frames, left, right, consumed, callback_count, updates, quantum;
  std::uint64_t clock_us;
  unsigned delay_frames;
};
// Singleton diagnostic sink, call from the same foreground main thread.
// Copies native-endian interleaved stereo PCM, accepts only finite 48k window.
// Not a Kodi IAESink implementation; no active shared AX owner is modified.
bool audio_start(const std::int16_t* interleaved,unsigned frames,unsigned sample_rate=pcm::rate,unsigned channels=2);
AudioSnapshot audio_poll();
bool audio_abort();  // Explicit stop; never returns drained based on wall time.
bool audio_close();  // Stop/deregister/free/AXQuit and restore caller affinity.
}
