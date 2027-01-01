#include "profiles/Profile.h"
#include <tinyxml.h>
#include <cstdio>
#include <cstdlib>
#include <string>

static unsigned checks=0;
static void check(bool result)
{
  ++checks;
  if (!result)
  {
    std::fprintf(stderr,"PROFILE_BAD check=%u\n", checks);
    std::abort();
  }
}
static void expect(const CProfile& p, int id)
{
  check(p.getId()==id);
  check(p.getName()=="Synthetic & Profile");
  check(p.getDirectory()=="memory/alpha profile");
  check(p.getThumb()=="memory/thumb.png");
  check(!p.hasDatabases() && p.canWriteDatabases());
  check(!p.hasSources() && !p.canWriteSources());
  check(p.hasAddons());
}
int main()
{
  // Sintetico e in memoria: non accede ad alcun profilo reale.
  TiXmlDocument doc;
  doc.Parse("<profile><name>Synthetic &amp; Profile</name>"
            "<directory urlencoded=\"yes\">memory/alpha%20profile</directory>"
            "<thumbnail>memory/thumb.png</thumbnail>"
            "<hasdatabases>off</hasdatabases><canwritedatabases>yes</canwritedatabases>"
            "<hassources>0</hassources><canwritesources>disabled</canwritesources></profile>");
  check(!doc.Error() && doc.RootElement()!=nullptr);
  CProfile p("memory/default","Default",99);
  p.Load(doc.RootElement(),42);
  expect(p,42);
  TiXmlDocument saved;
  auto* root=saved.InsertEndChild(TiXmlElement("profiles"));
  check(root!=nullptr);
  p.Save(root);
  auto* profile=root->FirstChildElement("profile");
  check(profile!=nullptr);
  auto* path=profile->FirstChildElement("directory");
  check(path!=nullptr && path->Attribute("pathversion")!=nullptr &&
        std::string(path->Attribute("pathversion"))=="1");
  TiXmlPrinter printer;
  check(saved.Accept(&printer));
  TiXmlDocument reload;
  reload.Parse(printer.CStr());
  check(!reload.Error() && reload.RootElement()!=nullptr);
  CProfile again;
  again.Load(reload.RootElement()->FirstChildElement("profile"),77);
  expect(again,42);
  TiXmlDocument defaults;
  defaults.Parse("<profile><id>51</id><name>Second</name></profile>");
  CProfile defaultProfile("memory/default","Initial",99);
  defaultProfile.Load(defaults.RootElement(),88);
  check(defaultProfile.getId()==51 && defaultProfile.getName()=="Second");
  check(defaultProfile.getDirectory()=="memory/default" &&
        defaultProfile.hasDatabases() && defaultProfile.canWriteDatabases() &&
        defaultProfile.hasSources() && defaultProfile.canWriteSources());
  std::printf("KODI_PROFILE_MODEL_HOST_PASS checks=%u original=1 memory_only=1\n",checks);
}
