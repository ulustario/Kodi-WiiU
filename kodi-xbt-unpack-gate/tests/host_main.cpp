// SPDX-License-Identifier: GPL-2.0-or-later
#include "reader_probe.hpp"
#include "unpack_probe.hpp"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <cstdio>
namespace {void Print(const std::string& line){std::puts(line.c_str());}}
int main(int argc,char** argv){
 if(argc!=2)return 2;
 CServiceBroker::CreateLogging();
 const bool reader=kodi_xbt_probe::Run(argv[1],Print),unpack=kodi_xbt_probe::Unpack(argv[1],Print);
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 return reader&&unpack?0:1;
}
