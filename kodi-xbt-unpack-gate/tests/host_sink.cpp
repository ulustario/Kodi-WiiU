// SPDX-License-Identifier: GPL-2.0-or-later
// Host: vera uscita stdout con sink spdlog, non sostituzione del CLog.
#include "utils/IPlatformLog.h"
#include <spdlog/sinks/stdout_sinks.h>
#include <spdlog/sinks/dist_sink.h>
namespace {
class HostPlatformLog final:public IPlatformLog{
public:
 spdlog_filename_t GetLogFilename(const std::string& filename)const override{return filename;}
 void AddSinks(std::shared_ptr<spdlog::sinks::dist_sink<std::mutex>> sink)const override{
  sink->add_sink(std::make_shared<spdlog::sinks::stdout_sink_mt>());
 }
};
}
std::unique_ptr<IPlatformLog> IPlatformLog::CreatePlatformLog(){return std::make_unique<HostPlatformLog>();}
