// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "bridge.hpp"
#if defined(__WIIU__)
#include <vpad/input.h>
namespace kodi_vpad_touch {
struct PollResult{int count;VPADReadError error;bool touched;bool calibrationCalled;bool calibratedValid;uint16_t x,y;};
PollResult Poll(Bridge& bridge);
VPADTouchData Calibrate(const VPADTouchData& raw);
}
#endif
