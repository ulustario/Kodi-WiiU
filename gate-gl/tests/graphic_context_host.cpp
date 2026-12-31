// SPDX-License-Identifier: GPL-2.0-or-later
#include "../source/graphic_context_probe.hpp"
#include <cstdio>
int main() {
  const unsigned failures=kodi_clip_gate::probe();
  CRect v,uv;
  const bool draw=kodi_clip_gate::draw_geometry(v,uv);
  std::printf("KODI_CLIP_HOST_%s checks=%u failure=%u draw_geometry=%u\n",
    failures||!draw?"FAIL":"PASS",kodi_clip_gate::checks,failures,(unsigned)draw);
  return failures||!draw?1:0;
}
