// SPDX-License-Identifier: GPL-2.0-or-later
#include "guilib/TextureBundle.h"
#include "guilib/XBTFReader.h"
#include "filesystem/XbtManager.h"
#include "URL.h"
#include "ServiceBroker.h"
#include "kodi_clog_original.h"
#include <iostream>
#include <vector>
#include <filesystem>
#include <chrono>
int main(int argc,char** argv){
 if(argc!=2)return 2;
 CServiceBroker::CreateLogging();
 unsigned n=0;bool ok=true;auto ck=[&](bool v,const char* s){++n;ok=v&&ok;std::cout<<s<<(v?" PASS":" FAIL")<<"\n";};
 {
  CTextureBundle b;std::string path=argv[1];
  ck(!b.HasFile("textures/edge.png")&&b.GetTexturesFromPath("textures").empty(),"closed");
  ck(!b.OpenLocalBundle("unsupported://fixture"),"scheme");
  ck(b.OpenLocalBundle(path),"open");
  ck(b.HasFile("  TEXTURES\\EDGE.PNG  "),"normalized_has");
  ck(!b.HasFile("textures/missing.png"),"missing");
  ck(b.HasFile("textures/empty.png"),"empty_exists");
  const std::vector<std::string> expected{"textures/edge.png","textures/empty.png","textures/pulse.png","textures/stripes.png"};
  ck(b.GetTexturesFromPath("  TeXtUrEs\\  ")==expected,"list");
  ck(b.GetTexturesFromPath("other").empty(),"no_match");
  ck(b.GetTexturesFromPath("C:\\textures").empty()&&b.GetTexturesFromPath("unsupported://fixture").empty(),"nonlocal_list");
  CURL url;url.SetFileName(path);std::shared_ptr<CXBTFReader> retained;
  ck(XFILE::CXbtManager::GetInstance().GetReader(url,retained)&&retained&&retained.use_count()==3,"manager_owner");
  std::filesystem::last_write_time(path,std::filesystem::last_write_time(path)+std::chrono::seconds(5));
  ck(b.HasFile("textures/edge.png")&&retained&&!retained->IsOpen(),"mtime_reload");
  std::shared_ptr<CXBTFReader> fresh;
  ck(XFILE::CXbtManager::GetInstance().GetReader(url,fresh)&&fresh&&fresh!=retained&&fresh.use_count()==3,"new_reader");
  b.Close();ck(fresh&&!fresh->IsOpen()&&fresh.use_count()==2&&!b.HasFile("textures/edge.png"),"close_retained");
  ck(b.OpenLocalBundle(path)&&b.HasFile("textures/stripes.png"),"reopen");b.Close();
 }
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 std::cout<<"KODI_WRAPPER_LOCAL_HOST "<<(ok?"PASS":"FAIL")<<" checks="<<n<<"\n";return ok&&n==14?0:1;
}
