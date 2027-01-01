#include "route.hpp"
#include <cstdlib>
namespace kodi_touch_route {
namespace {const PlaybackContext* context=nullptr;}
const PlaybackContext& Playback(){if(!context)std::abort();return *context;}
PlaybackScope::PlaybackScope(const PlaybackContext& c):previous(context){context=&c;}
PlaybackScope::~PlaybackScope(){context=previous;}
}
