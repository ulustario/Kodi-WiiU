/* Core CLog originale con piattaforma Wii U reale e lifecycle ServiceBroker reale. */
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include "utils/StringUtils.h"
#include <coreinit/debug.h>
#include <whb/proc.h>
#include <spdlog/sinks/base_sink.h>
#include <spdlog/sinks/dist_sink.h>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <utility>
#include <vector>

static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
bool KodiPreviousPlatformLogRun();
namespace {
using Row=std::pair<spdlog::level::level_enum,std::string>;
class PayloadObserver final : public spdlog::sinks::base_sink<std::mutex>
{
public:
    std::vector<Row> messages()
    {
        std::lock_guard<std::mutex> lock(mutex_);
        return messages_;
    }
protected:
    void sink_it_(const spdlog::details::log_msg& message) override
    {
        const std::string text(message.payload.data(),message.payload.size());
        if(text.compare(0,17,"KODI_CLOG_NATIVE_")==0)
            messages_.emplace_back(message.level,text);
    }
    void flush_() override {}
private:
    std::vector<Row> messages_;
};
bool clog_gate()
{
    if(CServiceBroker::IsLoggingUp())return false;
    CServiceBroker::CreateLogging();
    if(!CServiceBroker::IsLoggingUp())return false;
    CLog& log=CServiceBroker::GetLogging();
    auto general=log.GetLogger("general");
    if(!general||spdlog::default_logger()!=general||general->name()!="general"||
       general->sinks().size()!=1||log.GetLogLevel()!=LOG_LEVEL_DEBUG||
       general->level()!=spdlog::level::trace||!log.IsLogLevelLogged(LOGDEBUG)||
       log.CanLogComponent(LOGVIDEO)||log.CanLogComponent(0))return false;
    auto dist=std::dynamic_pointer_cast<spdlog::sinks::dist_sink_mt>(general->sinks()[0]);
    if(!dist)return false;
    auto observer=std::make_shared<PayloadObserver>();
    dist->add_sink(observer);
    OSReport("KODI_WIIU_CLOG_BEGIN broker_before=0 broker_live=1 original_general=1\n");
    // Il template CLog originale effettua la formattazione fmt e l'allineamento
    // delle righe, poi usa il vero logger spdlog del ServiceBroker.
    CLog::Log(LOGINFO,"KODI_CLOG_NATIVE_FORMAT fmt={} hex={:04x} percent={}",42,42,"100%");
    CLog::Log(LOGWARNING,"KODI_CLOG_NATIVE_MULTI first\nsecond");
    const std::string payload(1200,'x');
    const std::string long_text="KODI_CLOG_NATIVE_LONG head="+payload+" tail=end";
    CLog::Log(LOGINFO,"KODI_CLOG_NATIVE_LONG head={} tail=end",payload);
    std::string utf8;
    for(unsigned i=0;i<151;++i)utf8+=u8"\u00e9\u20ac\U0001F3AE";
    if(utf8.size()!=1359)return false;
    const std::string utf8_text="KODI_CLOG_NATIVE_UTF8 head="+utf8+" tail=end";
    CLog::Log(LOGINFO,"KODI_CLOG_NATIVE_UTF8 head={} tail=end",utf8);
    log.SetLogLevel(LOG_LEVEL_NORMAL);
    if(log.GetLogLevel()!=LOG_LEVEL_NORMAL||general->level()!=spdlog::level::info||
       log.IsLogLevelLogged(LOGDEBUG)||!log.IsLogLevelLogged(LOGINFO|LOGVIDEO))return false;
    log.SetLogLevel(LOG_LEVEL_MAX+1);
    log.SetLogLevel(LOG_LEVEL_NONE-1);
    if(log.GetLogLevel()!=LOG_LEVEL_NORMAL||general->level()!=spdlog::level::info)return false;
    CLog::Log(LOGDEBUG,"KODI_CLOG_NATIVE_HIDDEN_DEBUG");
    CLog::Log(LOGINFO,static_cast<uint32_t>(LOGVIDEO),"KODI_CLOG_NATIVE_HIDDEN_COMPONENT");
    CLog::Log(LOGWARNING,"KODI_CLOG_NATIVE_NORMAL visible=1");
    log.SetLogLevel(LOG_LEVEL_NONE);
    if(log.GetLogLevel()!=LOG_LEVEL_NONE||general->level()!=spdlog::level::off||
       log.IsLogLevelLogged(LOGFATAL))return false;
    CLog::Log(LOGFATAL,"KODI_CLOG_NATIVE_HIDDEN_OFF");
    log.SetLogLevel(LOG_LEVEL_DEBUG);
    if(general->level()!=spdlog::level::trace||!log.IsLogLevelLogged(LOGDEBUG))return false;
    std::thread worker([]{CLog::Log(LOGERROR,"KODI_CLOG_NATIVE_WORKER id={}",7);});
    worker.join();
    auto named=log.GetLogger("wiiu-clog-extra");
    if(!named||log.GetLogger("wiiu-clog-extra")!=named||spdlog::get("wiiu-clog-extra")!=named)
        return false;
    named->info("KODI_CLOG_NATIVE_NAMED value={}",11);
    const std::vector<Row> expected={
        {spdlog::level::info,"KODI_CLOG_NATIVE_FORMAT fmt=42 hex=002a percent=100%"},
        {spdlog::level::warn,"KODI_CLOG_NATIVE_MULTI first\n"+std::string(51,' ')+"second"},
        {spdlog::level::info,long_text},
        {spdlog::level::info,utf8_text},
        {spdlog::level::warn,"KODI_CLOG_NATIVE_NORMAL visible=1"},
        {spdlog::level::err,"KODI_CLOG_NATIVE_WORKER id=7"},
        {spdlog::level::info,"KODI_CLOG_NATIVE_NAMED value=11"},
    };
    std::string replacement="a\nb\n";
    if(observer->messages()!=expected||StringUtils::Replace(replacement,"\n","|")!=2||replacement!="a|b|")return false;
    OSReport("KODI_WIIU_CLOG_ORACLE payloads=7 multiline_spaces=51 long_payload=1200 utf8_payload_bytes=1359 observer_full=1 string_replace=1 levels=1 invalid_level=1 component_suppressed=1 worker_joined=1\n");
    std::weak_ptr<spdlog::logger> weak_general=general,weak_named=named;
    spdlog::drop(named->name());
    named.reset();general.reset();dist.reset();observer.reset();
    if(!weak_named.expired())return false;
    CServiceBroker::DestroyLogging();
    if(CServiceBroker::IsLoggingUp()||!weak_general.expired()||spdlog::get("general"))
        return false;
    // Secondo giro: stessa implementazione reale, nessun accesso dopo distruzione.
    CServiceBroker::CreateLogging();
    if(!CServiceBroker::IsLoggingUp())return false;
    auto recreated=CServiceBroker::GetLogging().GetLogger("general");
    if(!recreated||spdlog::default_logger()!=recreated)return false;
    std::weak_ptr<spdlog::logger> weak_again=recreated;
    CLog::Log(LOGINFO,"KODI_CLOG_NATIVE_RECREATE ok=1");
    recreated.reset();
    CServiceBroker::DestroyLogging();
    if(CServiceBroker::IsLoggingUp()||!weak_again.expired()||spdlog::get("general"))
        return false;
    spdlog::shutdown();
    OSReport("KODI_WIIU_CLOG_LIFETIME named_expired=1 general_expired=1 recreate=1 final_expired=1 broker_down=1\n");
    return true;
}
}
int main()
{
    WHBProcInit();
    bool ok=KodiPreviousPlatformLogRun();
    OSReport("KODI_WIIU_PLATFORM_LOG_%s rc=%d (native IPlatformLog, no CLog or ServiceBroker)\n",
        ok?"PASS":"FAIL",ok?0:1);
    if(ok)ok=clog_gate();
    if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
    spdlog::shutdown();
    OSReport("KODI_WIIU_CLOG_%s rc=%d (bounded original CLog, actual ServiceBroker logging lifetime)\n",
        ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
