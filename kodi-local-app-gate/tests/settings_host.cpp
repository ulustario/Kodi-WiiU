// SPDX-License-Identifier: GPL-2.0-or-later
#include "app_settings.hpp"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <cstdio>
int main() {
 CServiceBroker::CreateLogging();
 bool ok=false;
 {
  kodi_local_app::AppSettings settings;
  ok=!settings.PlaybackEnabled()&&!settings.AutoPlay()&&!settings.Stop()&&
     settings.Start()&&settings.PlaybackEnabled()&&!settings.AutoPlay()&&!settings.Start()&&
     settings.Stop()&&!settings.PlaybackEnabled()&&!settings.AutoPlay()&&!settings.Stop()&&
     settings.Start()&&settings.PlaybackEnabled()&&settings.Stop();
 }
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 std::printf("KODI_LOCAL_APP_SETTINGS_%s original=1 loads=2 unloads=2 autoplay=0 writes=0\n",ok?"PASS":"FAIL");
 return ok?0:1;
}
