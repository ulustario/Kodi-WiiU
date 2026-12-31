// SPDX-License-Identifier: GPL-2.0-or-later
#include "reader_probe.hpp"
#include "unpack_probe.hpp"
#include "manager_probe.hpp"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <coreinit/debug.h>
#include <whb/proc.h>
#ifndef __WIIU__
#error Usare la piattaforma Wii U reale
#endif
static_assert(__BYTE_ORDER__==__ORDER_BIG_ENDIAN__&&sizeof(void*)==4,"ABI PowerPC Wii U");
namespace {void Print(const std::string& line){OSReport("%s\n",line.c_str());}}
int main(){
 WHBProcInit();
 CServiceBroker::CreateLogging();
 OSReport("KODI_XBT_MANAGER_START provider=OSMutex endian=big pointer=32 path=fs:/vol/content/xbt-fixtures\n");
 OSReport("KODI_UNPACK_START endian=big pointer=32 path=fs:/vol/content/xbt-fixtures\n");
 const std::string path="fs:/vol/content/xbt-fixtures";
 const bool a=kodi_xbt_probe::Run(path,Print),b=kodi_xbt_probe::Unpack(path,Print);
 const bool prior=a&&b;
 OSReport("KODI_UNPACK_GATE_%s rc=%d (lettore e LZO, non GUI completa)\n",prior?"PASS":"FAIL",prior?0:1);
 const bool manager=kodi_xbt_probe::Manager(path,Print);
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 const bool ok=prior&&manager;
 OSReport("KODI_XBT_MANAGER_GATE_%s rc=%d (bundle locale, non GUI completa)\n",ok?"PASS":"FAIL",ok?0:1);
 WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
 return ok?0:1;
}
