/* Test interfaccia reale Kodi e dipendenze fmt/spdlog native, senza CLog fittizio. */
#include <coreinit/debug.h>
#include <whb/proc.h>
#include "utils/IPlatformLog.h"
#include <fmt/format.h>
#include <spdlog/spdlog.h>
#include <spdlog/version.h>
#include <spdlog/sinks/base_sink.h>
#include <spdlog/sinks/dist_sink.h>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

static_assert(sizeof(void*)==4,"PPC32");
static_assert(FMT_VERSION==90100,"Versione fmt fissata");
static_assert(SPDLOG_VER_MAJOR==1&&SPDLOG_VER_MINOR==10&&SPDLOG_VER_PATCH==0,
              "Versione spdlog fissata");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
namespace {
// Sink osservatore reale, separato dal sink Wii U: non sostituisce OSReport.
class ObserverSink final : public spdlog::sinks::base_sink<std::mutex>
{
public:
    std::vector<std::string> messages()
    {
        std::lock_guard<std::mutex> lock(mutex_);
        return messages_;
    }
    unsigned flushes()
    {
        std::lock_guard<std::mutex> lock(mutex_);
        return flushes_;
    }
protected:
    void sink_it_(const spdlog::details::log_msg& message) override
    {
        spdlog::memory_buf_t formatted;
        formatter_->format(message,formatted);
        messages_.push_back(fmt::to_string(formatted));
    }
    void flush_() override {++flushes_;}
private:
    std::vector<std::string> messages_;
    unsigned flushes_=0;
};

bool run()
{
    auto platform=IPlatformLog::CreatePlatformLog();
    if(!platform||platform->GetLogFilename("fs:/vol/content/kodi.log")!="fs:/vol/content/kodi.log")
        return false;
    OSReport("KODI_WIIU_PLATFORM_LOG_FACTORY filename=1 fmt=9.1.0 spdlog=1.10.0\n");
    auto dist=std::make_shared<spdlog::sinks::dist_sink_mt>();
    platform->AddSinks(dist); // vero sink Wii U.
    auto observer=std::make_shared<ObserverSink>();
    dist->add_sink(observer);
    auto logger=std::make_shared<spdlog::logger>("wiiu-native",dist);
    std::weak_ptr<spdlog::logger> weak=logger;
    spdlog::initialize_logger(logger);
    spdlog::set_default_logger(logger);
    logger->set_pattern("%l|%n|%v");
    logger->set_level(spdlog::level::info);
    logger->flush_on(spdlog::level::err);
    if(spdlog::get("wiiu-native")!=logger||spdlog::default_logger()!=logger||
       fmt::format("fmt={} hex={:04x}",42,42)!="fmt=42 hex=002a")return false;
    logger->debug("hidden-debug");
    logger->info("fmt={} hex={:04x} percent={}",42,42,"100%");
    std::thread worker([logger]{logger->warn("worker={}",7);});
    worker.join();
    logger->error("final={}",3);
    logger->set_level(spdlog::level::off);
    logger->critical("hidden-critical");
    logger->flush();
    const std::vector<std::string> expected={
        "info|wiiu-native|fmt=42 hex=002a percent=100%\n",
        "warning|wiiu-native|worker=7\n",
        "error|wiiu-native|final=3\n"};
    if(observer->messages()!=expected||observer->flushes()!=2)return false;
    OSReport("KODI_WIIU_PLATFORM_LOG_LEVEL messages=3 debug_suppressed=1 off_suppressed=1 format=1 multiline=0\n");
    OSReport("KODI_WIIU_PLATFORM_LOG_FLUSH count=2 error_auto=1 explicit=1 worker_joined=1\n");
    spdlog::drop("wiiu-native");
    if(spdlog::get("wiiu-native")||spdlog::default_logger())return false;
    logger.reset();
    if(!weak.expired())return false;
    platform.reset();dist.reset();observer.reset();
    spdlog::shutdown();
    OSReport("KODI_WIIU_PLATFORM_LOG_LIFETIME dropped=1 weak_expired=1 shutdown=1\n");
    return true;
}
}
int main()
{
    WHBProcInit();
    bool ok=run();
    OSReport("KODI_WIIU_PLATFORM_LOG_%s rc=%d (native IPlatformLog, no CLog or ServiceBroker)\n",
        ok?"PASS":"FAIL",ok?0:1);
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    return ok?0:1;
}
