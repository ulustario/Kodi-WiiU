#include "filesystem/SpecialProtocol.h"
#include "URL.h"
#include "ServiceBroker.h"
#include "kodi_clog_original.h"
#include <cstdio>
#include <cstdlib>
#include <string>
static unsigned checks=0;
static void check(bool result)
{
  ++checks;
  if (!result)
  {
    std::fprintf(stderr,"SPECIAL_PROFILE_PATH_BAD check=%u\n", checks);
    std::abort();
  }
}
int main()
{
  CServiceBroker::CreateLogging();
  // Nessun accesso al filesystem: fixture letterale separata.
  const std::string root="/tmp/kodi-posix-host-special";
  check(CSpecialProtocol::TranslatePath(std::string("special://masterprofile/profiles.xml")).empty());
  CSpecialProtocol::SetMasterProfilePath(root);
  CSpecialProtocol::SetProfilePath(root+"/profiles/test");
  CSpecialProtocol::SetHomePath(root+"/home");
  check(CSpecialProtocol::TranslatePath(std::string("special://masterprofile/profiles.xml"))==root+"/profiles.xml");
  check(CSpecialProtocol::TranslatePath(std::string("special://profile/settings.xml"))==root+"/profiles/test/settings.xml");
  check(CSpecialProtocol::TranslatePath(std::string("special://home/data.xml"))==root+"/home/data.xml");
  CURL structured;
  structured.SetProtocol("special");structured.SetFileName("masterprofile/profiles.xml");
  check(CSpecialProtocol::TranslatePath(structured)==root+"/profiles.xml");
  structured.SetHostName("synthetic.invalid");
  check(CSpecialProtocol::TranslatePath(structured).empty());
  structured.SetHostName("");
  structured.SetProtocol("file");
  check(CSpecialProtocol::TranslatePath(structured).empty());
  structured.SetProtocol("special");structured.SetFileName("masterprofile/../test");
  check(CSpecialProtocol::TranslatePath(structured).empty());
  for (const char* path:{"special://subtitles/test","special://unknown/test",
                         "special://masterprofile/../test","special://masterprofile//test",
                         "special://masterprofile/a//test","special://masterprofile/%2e/test",
                         "special://masterprofile/a\\test","special://masterprofile/",
                         "not-special", "special://database/test"})
    check(CSpecialProtocol::TranslatePath(std::string(path)).empty());
  CSpecialProtocol::SetMasterProfilePath("/tmp/unrelated");
  check(CSpecialProtocol::TranslatePath(std::string("special://masterprofile/profiles.xml")).empty());
  CSpecialProtocol::SetMasterProfilePath("");
  CSpecialProtocol::SetProfilePath("");
  CSpecialProtocol::SetHomePath("");
  check(CSpecialProtocol::TranslatePath(std::string("special://masterprofile/profiles.xml")).empty());
  CServiceBroker::DestroyLogging();
  std::printf("KODI_SPECIAL_PROFILE_PATH_HOST_PASS checks=%u original_local_branch=1 files=0\n",checks);
}
