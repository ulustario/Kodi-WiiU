// SPDX-License-Identifier: GPL-2.0-or-later
#include "reader_probe.hpp"
#include <coreinit/debug.h>
#include <whb/proc.h>
#ifndef WORDS_BIGENDIAN
#error Il formato XBTF little-endian richiede conversione sul PowerPC
#endif
static_assert(__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC Wii U big-endian");
static_assert(sizeof(void*)==4,"ABI Wii U 32 bit");
namespace {
void Print(const std::string& line){OSReport("%s\n",line.c_str());}
}
int main(){
  WHBProcInit();
  OSReport("KODI_XBT_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures\n");
  const bool ok=kodi_xbt_probe::Run("fs:/vol/content/xbt-fixtures",Print);
  OSReport("KODI_XBT_GATE_%s rc=%d (lettore bundle, non GUI completa)\n",ok?"PASS":"FAIL",ok?0:1);
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  return ok?0:1;
}
