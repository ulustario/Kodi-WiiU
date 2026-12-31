// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <gl/gl.h>
#include <array>
namespace kodi_texture_probe {
struct Sample {int x=0,y=0;std::array<unsigned char,4> got{};};
struct Result {
  std::array<Sample,8> samples{{{8,8,{}},{16,8,{}},{24,8,{}},{8,24,{}},{16,24,{}},{24,24,{}},{1,1,{}},{30,30,{}}}};
  unsigned width=0,height=0,pitch=0;
  bool aligned=false,padding=false,sourceUnchanged=false,retained=false,released=false,reused=false,deferred=false,flushed=false,freed=false;
  bool pass=false;
};
Result Run(GLuint fbo);
Result RunDistinctEdge(GLuint fbo);
}
