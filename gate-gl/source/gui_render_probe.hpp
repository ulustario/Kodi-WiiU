// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "system_gl.h"
#include <array>
namespace kodi_gui_render_probe {
struct Sample {int x=0,y=0;std::array<unsigned char,4> got{};};
struct Phase {
  unsigned mode=0,vertices=0,indices=0;
  bool exactIndices=false,rect=false,clipRestored=false;
  std::array<Sample,10> samples{};
};
struct Result {
  std::array<Phase,8> phases{};
  bool hidden=false,borderClamp=false,aspectPixels=false,mapReleased=false,deferred=false,flushed=false,freed=false,pass=false;
};
Result Run(GLuint fbo);
}
