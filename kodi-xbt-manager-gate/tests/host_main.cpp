// SPDX-License-Identifier: GPL-2.0-or-later
#include "reader_probe.hpp"
#include "unpack_probe.hpp"
#include "manager_probe.hpp"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include "URL.h"
#include "filesystem/XbtManager.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <string>
namespace {
void Print(const std::string& line){std::puts(line.c_str());}
bool Timestamp(const std::string& directory){
 namespace fs=std::filesystem;
 std::string pattern=(fs::temp_directory_path()/"kodi-xbt-reload-XXXXXX").string();
 char* dir=mkdtemp(pattern.data());
 if(!dir)return false;
 const fs::path path=fs::path(dir)/"valid.xbt";
 struct Cleanup{fs::path dir;~Cleanup(){std::error_code e;fs::remove_all(dir,e);}} cleanup{dir};
 fs::copy_file(fs::path(directory)/"valid.xbt",path);
 auto initial=fs::last_write_time(path)-std::chrono::hours(1);
 fs::last_write_time(path,initial);
 CURL url;url.SetFileName(path.string());
 auto& manager=XFILE::CXbtManager::GetInstance();
 CXBTFReaderPtr old,fresh;
 const bool opened=manager.GetReader(url,old);
 const auto before=old?old->GetLastModificationTimestamp():0;
 fs::last_write_time(path,initial+std::chrono::minutes(10));
 const auto modified=old?old->GetLastModificationTimestamp():0;
 const bool reopened=manager.GetReader(url,fresh);
 const bool ok=opened&&reopened&&old&&fresh&&old!=fresh&&!old->IsOpen()&&fresh->IsOpen()&&
     before>0&&modified>before&&fresh->GetLastModificationTimestamp()==modified;
 manager.Release(url);
 Print(std::string("KODI_XBT_MANAGER_TIMESTAMP ")+(ok&&fresh&&!fresh->IsOpen()?"PASS":"FAIL")+" (actual host file mtime)");
 return ok&&fresh&&!fresh->IsOpen();
}
}
int main(int argc,char** argv){
 if(argc!=2)return 2;
 CServiceBroker::CreateLogging();
 const bool a=kodi_xbt_probe::Run(argv[1],Print),b=kodi_xbt_probe::Unpack(argv[1],Print),c=kodi_xbt_probe::Manager(argv[1],Print);
 const bool d=Timestamp(argv[1]);
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 return a&&b&&c&&d?0:1;
}
