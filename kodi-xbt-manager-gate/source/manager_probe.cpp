// SPDX-License-Identifier: GPL-2.0-or-later
#include "manager_probe.hpp"
#include "URL.h"
#include "filesystem/XbtManager.h"
#include "guilib/XBTFReader.h"
#include "guilib/TextureBundleXBT.h"
#include <algorithm>
#include <cstdio>
namespace kodi_xbt_probe {
namespace {
struct Test{
 Output out;unsigned checks=0,failed=0;
 void check(const char* label,bool ok){++checks;if(!ok)++failed;out(std::string("KODI_XBT_MANAGER_CHECK ")+label+" "+(ok?"PASS":"FAIL"));}
 void payload(const char* name,const std::vector<uint8_t>& data){
  uint32_t hash=2166136261u;for(auto b:data){hash^=b;hash*=16777619u;}
  char line[120];std::snprintf(line,sizeof(line),"KODI_XBT_MANAGER_PAYLOAD %s bytes=%u fnv=%08x",name,static_cast<unsigned>(data.size()),hash);out(line);
 }
};
uint32_t hash(const std::vector<uint8_t>& data){uint32_t h=2166136261u;for(auto b:data){h^=b;h*=16777619u;}return h;}
CURL local(const std::string& file){CURL url;url.SetFileName(file);return url;}
std::vector<uint8_t> unpack(const CXBTFReaderPtr& reader,const char* file){
 CXBTFFile entry;
 if(!reader||!reader->IsOpen()||!reader->Get(file,entry)||entry.GetFrames().size()!=1)return {};
 return CTextureBundleXBT::UnpackFrame(*reader,entry.GetFrames()[0]);
}
}
bool Manager(const std::string& directory,Output out){
 Test t{out};
 auto& manager=XFILE::CXbtManager::GetInstance();
 const std::string path=directory+"/valid.xbt";
 const CURL localUrl=local(path);
 t.check("local_url",localUrl.GetProtocol().empty()&&localUrl.GetFileName()==path&&localUrl.GetFileType()=="xbt");
 CURL alias;alias.SetProtocol("XBT");alias.SetHostName(CURL::Decode(CURL::Encode(path)));alias.SetFileName("textures/clock.png");
 t.check("xbt_alias",alias.IsProtocol("xbt")&&alias.GetHostName()==path&&alias.GetFileName()=="textures/clock.png");
 CUrlOptions options;options.AddOptions("?a=alpha%20beta&flag");
 CVariant option;
 t.check("real_url_options",options.GetOption("a",option)&&option.asString()=="alpha beta"&&
     options.HasOption("flag")&&options.GetOptionsString(true)=="?a=alpha%20beta&flag");
 CXBTFReaderPtr first,second,packed,next;
 const bool opened=manager.GetReader(localUrl,first);
 t.check("open_local",opened&&first&&first->IsOpen());
 const bool aliasOpened=manager.GetReader(alias,second);
 t.check("same_reader",opened&&aliasOpened&&first==second&&first.use_count()==3);
 std::vector<CXBTFFile> files;
 bool listed=manager.GetFiles(alias,files);
 t.check("list_alias",listed&&files.size()==2&&
     std::any_of(files.begin(),files.end(),[](const auto& f){return f.GetPath()=="textures/clock.png";})&&
     std::any_of(files.begin(),files.end(),[](const auto& f){return f.GetPath()=="textures/animation.gif";}));
 t.check("has_alias",manager.HasFiles(localUrl)&&manager.HasFiles(alias));
 auto bytes=unpack(second,"textures/clock.png");t.payload("raw",bytes);
 t.check("raw_manager_bytes",bytes.size()==24&&hash(bytes)==0xc45835f9u);
 const CURL packedUrl=local(directory+"/packed-valid.xbt");
 const bool packedOpened=manager.GetReader(packedUrl,packed);
 t.check("distinct_reader",packedOpened&&packed&&packed->IsOpen()&&packed!=first);
 bytes=unpack(packed,"textures/stripes.png");t.payload("packed",bytes);
 t.check("packed_manager_bytes",bytes.size()==256&&hash(bytes)==0xdeb16045u);
 CXBTFReaderPtr rejected;
 const CURL missing=local(directory+"/not-there.xbt"),bad=local(directory+"/bad-magic.xbt");
 t.check("missing",!manager.GetReader(missing,rejected)&&!rejected&&!manager.HasFiles(missing));
 t.check("malformed",!manager.GetReader(bad,rejected)&&!rejected&&!manager.HasFiles(bad));
 auto kept=first;
 t.check("failure_preserves_out",!manager.GetReader(missing,kept)&&kept==first);
 kept.reset();
 CURL remote;remote.SetProtocol("http");remote.SetHostName("example.invalid");
 t.check("unsupported_scheme",!manager.GetReader(remote,rejected)&&!rejected);
 CURL nested;nested.SetProtocol("xbt");nested.SetHostName("http://example.invalid/fixture.xbt");
 t.check("nested_scheme",!manager.GetReader(nested,rejected)&&!rejected);
 CURL nul=local(path+std::string("\0suffix",7));
 t.check("embedded_null",!manager.GetReader(nul,rejected)&&!rejected);
 manager.Release(alias);
 t.check("release_closes_retained",first&&second&&first==second&&!first->IsOpen()&&!second->IsOpen()&&first.use_count()==2);
 t.check("other_reader_alive",packed&&packed->IsOpen());
 const bool reopened=manager.GetReader(localUrl,next);
 t.check("reopen_new_object",reopened&&next&&next->IsOpen()&&next!=first&&!first->IsOpen());
 bytes=unpack(next,"textures/clock.png");t.payload("reopen",bytes);
 t.check("reopen_bytes",bytes.size()==24&&hash(bytes)==0xc45835f9u);
 manager.Release(localUrl);manager.Release(alias);
 t.check("double_release",next&&!next->IsOpen()&&packed&&packed->IsOpen());
 manager.Release(packedUrl);
 t.check("close_all",first&&!first->IsOpen()&&second&&!second->IsOpen()&&next&&!next->IsOpen()&&packed&&!packed->IsOpen());
 char line[128];std::snprintf(line,sizeof(line),"KODI_XBT_MANAGER_RESULT checks=%u failure=%u",t.checks,t.failed);out(line);
 return t.checks==22&&t.failed==0;
}
}
