// SPDX-License-Identifier: GPL-2.0-or-later
#include "utils/MathUtils.h"
#include <cstdio>
#ifndef DISABLE_MATHUTILS_ASM_ROUND_INT
#error Il target Wii U deve usare il ramo portabile originale Kodi
#endif
int main() {
  struct Sample {double input;int expected;} samples[]={
    {-3.75,-4},{-3.5,-3},{-3.25,-3},{-2.5,-2},{-1.6,-2},{-1.5,-1},
    {-.75,-1},{-.5,0},{-.25,0},{0,0},{.25,0},{.5,1},{.75,1},
    {1.5,2},{2.5,3},{3.6,4},{4.6,5},{26.6,27},{28.6,29},{32767.5,32768},
    {-32768.5,-32768}
  };
  unsigned failures=0;
  for(const auto& s:samples)if(MathUtils::round_int(s.input)!=s.expected)++failures;
  std::printf("KODI_MATHUTILS_WIIU_PORTABLE_HOST checks=%zu failure=%u\n",
    sizeof(samples)/sizeof(samples[0]),failures);
  return failures?1:0;
}
