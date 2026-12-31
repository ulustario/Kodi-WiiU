// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <gl/gl.h>
#include <array>
namespace kodi_real_shader_probe {
struct Sample {
  int x=0,y=0;
  std::array<unsigned char,4> got{};
};
struct Result {
  std::array<float,4> factors{};
  std::array<int,4> scissor{};
  std::array<Sample,5> samples{{{17,15,{}},{10,15,{}},{25,15,{}},{17,9,{}},{17,24,{}}}};
  bool enabled=false,hardwareClip=false,rotationRejected=false,freed=false;
  bool pass=false;
};
Result Run(GLuint fbo,GLuint texture);
} // namespace kodi_real_shader_probe
