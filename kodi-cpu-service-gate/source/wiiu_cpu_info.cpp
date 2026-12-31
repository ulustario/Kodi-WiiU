/* Adattatore CPU Wii U: valori di core e clock da API native; telemetria non inventata. */
#include "utils/CPUInfo.h"
#include <coreinit/core.h>
#include <coreinit/systeminfo.h>
#include <memory>

#if !defined(__WIIU__) || !defined(ESPRESSO) || !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Adattatore CPU specifico Wii U Espresso big endian"
#endif
static_assert(sizeof(void*)==4,"PPC32");
namespace {
class CCPUInfoWiiU final : public CCPUInfo
{
public:
    CCPUInfoWiiU()
    {
        const unsigned cores=OSGetCoreCount();
        m_cpuCount=cores<=32?int(cores):0;
        m_cpuModel="Wii U PowerPC";
        // Nessuna feature dell'enum Kodi provata/abilitata da questo backend.
        m_cpuFeatures=0;
        m_lastUsedPercentage=-1;
        for(int i=0;i<m_cpuCount;++i) {
            CoreInfo core{};
            core.m_id=i;
            m_cores.push_back(core);
        }
    }
    bool SupportsCPUUsage()const override {return false;}
    int GetUsedPercentage() override {return -1;}
    float GetCPUFrequency() override
    {
        const OSSystemInfo* info=OSGetSystemInfo();
        return info?static_cast<float>(info->coreClockSpeed)/1000000.0f:0.0f;
    }
    bool GetTemperature(CTemperature& temperature) override
    {
        temperature.SetValid(false);
        return false;
    }
};
}
std::shared_ptr<CCPUInfo> CCPUInfo::GetCPUInfo()
{
    return std::make_shared<CCPUInfoWiiU>();
}
