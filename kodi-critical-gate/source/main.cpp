// SPDX-License-Identifier: GPL-2.0-or-later
#include "critical_probe.hpp"
#include <coreinit/debug.h>
#include <whb/proc.h>
#ifndef __WIIU__
#error Usare la piattaforma Wii U reale
#endif
#include <coreinit/mutex.h>
static_assert(__BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC Wii U big-endian");
static_assert(sizeof(void*)==4 && sizeof(OSMutex)==0x2c,"ABI Wii U reale");
namespace {void Print(const std::string& line){OSReport("%s\n",line.c_str());}}
int main(){
 WHBProcInit();
 OSReport("KODI_CRITICAL_START provider=OSMutex endian=big pointer=32\n");
 const bool ok=kodi_critical::Run(Print);
 OSReport("KODI_CRITICAL_GATE_%s rc=%d (mutex ricorsivo, non condition variable)\n",ok?"PASS":"FAIL",ok?0:1);
 WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
 return ok?0:1;
}
