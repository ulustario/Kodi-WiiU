// SPDX-License-Identifier: GPL-2.0-or-later
#include "packet_bounds_vectors.h"
#include <cstdio>
int main(){
 const auto r=kodi_local_file_playback::packet_bounds_test::Run();
 if(!r.ok){std::printf("KODI_PACKET_BOUNDS_ORACLE_FAIL checks=%u got=%u want=%u\n",r.checks,r.actual,r.expected);return 1;}
 std::printf("KODI_PACKET_BOUNDS_ORACLE_PASS checks=%u\n",r.checks);return 0;
}
