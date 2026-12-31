/* Servizio CPU reale: broker Kodi originale, API native e dati non inventati. */
#include "utils/CPUInfo.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <coreinit/core.h>
#include <coreinit/systeminfo.h>
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <cmath>

static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
namespace {
bool gate()
{
    if(CServiceBroker::GetCPUInfo())return false;
    auto cpu=CCPUInfo::GetCPUInfo();
    if(!cpu)return false;
    std::weak_ptr<CCPUInfo> weak=cpu;
    CServiceBroker::RegisterCPUInfo(cpu);
    auto service=CServiceBroker::GetCPUInfo();
    if(!service||service!=cpu)return false;
    const OSSystemInfo* info=OSGetSystemInfo();
    unsigned count=OSGetCoreCount(),id=OSGetCoreId();
    if(!info||!count||id>=count||count>32||!info->coreClockSpeed||
       service->GetCPUCount()!=int(count)||
       std::fabs(service->GetCPUFrequency()-float(info->coreClockSpeed)/1000000.0f)>0.001f||
       service->GetCPUModel()!="Wii U PowerPC"||service->GetCPUFeatures()!=0)return false;
    OSReport("KODI_WIIU_CPU_SERVICE_NATIVE cores=%u clock_hz=%u current=%u matching=1 conservative_features=0\n",
             count,info->coreClockSpeed,id);
    for(unsigned i=0;i<count;++i)
        if(!service->HasCoreId(int(i))||service->GetCoreInfo(int(i)).m_id!=int(i))return false;
    if(service->HasCoreId(-1)||service->HasCoreId(int(count))||service->SupportsCPUUsage()||
       service->GetUsedPercentage()!=-1||!service->GetCoresUsageString().empty())return false;
    OSReport("KODI_WIIU_CPU_SERVICE_CORES valid_ids=1 invalid_rejected=1 usage_supported=0 unknown=-1 empty_usage=1\n");
    cpu.reset();
    if(weak.expired())return false;
    service.reset();
    if(weak.expired())return false;
    CServiceBroker::UnregisterCPUInfo();
    if(CServiceBroker::GetCPUInfo()||!weak.expired())return false;
    auto again=CCPUInfo::GetCPUInfo();
    if(!again)return false;
    std::weak_ptr<CCPUInfo> second=again;
    CServiceBroker::RegisterCPUInfo(std::move(again));
    if(again||second.expired()||!CServiceBroker::GetCPUInfo())return false;
    CServiceBroker::UnregisterCPUInfo();
    if(!second.expired()||CServiceBroker::GetCPUInfo())return false;
    OSReport("KODI_WIIU_CPU_SERVICE_LIFETIME register=1 retained=1 unregister=1 expired=1 recreate=1\n");
    return true;
}
}
int main()
{
    WHBProcInit();
    bool ok=!CServiceBroker::IsLoggingUp();
    if(ok)CServiceBroker::CreateLogging();
    if(ok)ok=CServiceBroker::IsLoggingUp()&&gate();
    CServiceBroker::UnregisterCPUInfo();
    if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
    spdlog::shutdown();
    if(ok)ok=!CServiceBroker::IsLoggingUp();
    OSReport("KODI_WIIU_CPU_SERVICE_%s rc=%d (native core/clock, no CPU usage/temperature claim)\n",ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
