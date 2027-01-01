#include "utils/IPlatformLog.h"
#include <spdlog/sinks/dist_sink.h>
#include <spdlog/sinks/stdout_sinks.h>
// Legitimate host-only platform logger; actual stderr sink, no mock broker.
class LocalHostLog final:public IPlatformLog {
public:
 spdlog_filename_t GetLogFilename(const std::string& p) const override{return p;}
 void AddSinks(std::shared_ptr<spdlog::sinks::dist_sink<std::mutex>> d) const override {
  d->add_sink(std::make_shared<spdlog::sinks::stderr_sink_mt>());
 }
};
std::unique_ptr<IPlatformLog> IPlatformLog::CreatePlatformLog(){return std::make_unique<LocalHostLog>();}
