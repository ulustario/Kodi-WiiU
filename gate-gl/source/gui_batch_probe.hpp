// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <gl/gl.h>
#include <array>
namespace kodi_gui_batch_probe {
struct Sample {int x=0,y=0;std::array<unsigned char,4> got{};};
struct Phase {
  unsigned mode=0,vertices=0,indices=0;
  bool exactIndices=false;
  std::array<Sample,9> samples{{{5,10,{}},{11,10,{}},{5,22,{}},{11,22,{}},
                               {21,10,{}},{27,10,{}},{21,22,{}},{27,22,{}},{16,16,{}}}};
};
struct Result {
  std::array<Phase,4> phases{};
  bool factory=false,clone=false,mainRefs=false,diffuseRefs=false,mapReleased=false,
      ownerRetained=false,diffuseDeferred=false,bothDeferred=false,flushed=false,freed=false;
  bool pass=false;
};
Result Run(GLuint fbo);
}
