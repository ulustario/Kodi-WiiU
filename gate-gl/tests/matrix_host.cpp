// SPDX-License-Identifier: GPL-2.0-or-later
#include "../source/matrix_probe.hpp"
#include <cstdio>

int main()
{
  const auto failure=kodi_matrix_gate::probe();
  std::printf("KODI_MATRIX_ORIGINAL_HOST_%s checks=12 failure=%u\n",failure?"FAIL":"PASS",failure);
  return failure?1:0;
}
