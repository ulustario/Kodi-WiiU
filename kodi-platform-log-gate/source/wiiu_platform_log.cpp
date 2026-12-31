/* Implementazione nativa dell'interfaccia IPlatformLog di Kodi per Wii U. */
#include "utils/IPlatformLog.h"
#include <coreinit/debug.h>
#include <spdlog/sinks/base_sink.h>
#include <spdlog/sinks/dist_sink.h>
#include <fmt/format.h>
#include <memory>
#include <mutex>
#include <string>

namespace {
class WiiUConsoleSink final : public spdlog::sinks::base_sink<std::mutex>
{
protected:
    void sink_it_(const spdlog::details::log_msg& message) override
    {
        spdlog::memory_buf_t formatted;
        formatter_->format(message,formatted);
        const std::string text=fmt::to_string(formatted);
        // Il formato è costante: caratteri '%' nel messaggio non sono formati.
        OSReport("%s",text.c_str());
    }
    void flush_() override
    {
        // OSReport è l'uscita diagnostica sincrona: nessun file del sink da svuotare.
    }
};
class WiiUPlatformLog final : public IPlatformLog
{
public:
    spdlog_filename_t GetLogFilename(const std::string& filename) const override
    {
        return filename;
    }
    void AddSinks(std::shared_ptr<spdlog::sinks::dist_sink<std::mutex>> distributionSink) const override
    {
        distributionSink->add_sink(std::make_shared<WiiUConsoleSink>());
    }
};
}
std::unique_ptr<IPlatformLog> IPlatformLog::CreatePlatformLog()
{
    return std::make_unique<WiiUPlatformLog>();
}
