/* CSettingsBase originale: fixture concreto, nessun servizio fittizio. */
#include "settings/SettingsBase.h"
#include "settings/SettingControl.h"
#include "settings/SettingsValueXmlSerializer.h"
#include "settings/lib/SettingsManager.h"
#include "settings/lib/ISettingsHandler.h"
#include "utils/Variant.h"
#include "utils/XBMCTinyXML.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <cstdio>
#include <string>
#include <vector>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
#define REPORT OSReport
#define SAY(s) OSReport("%s\n",s)
#else
#define REPORT std::printf
#define SAY(s) std::puts(s)
#endif
namespace {
constexpr char definition[]=R"xml(<settings version="2"><section id="gate"><category id="general"><group id="1">
 <setting id="gate.enabled" type="boolean"><level>0</level><default>true</default><control type="toggle" format="boolean"/></setting>
 <setting id="gate.level" type="integer"><level>0</level><default>4</default><control type="spinner" format="integer"/><constraints><minimum>0</minimum><maximum>10</maximum><step>1</step></constraints></setting>
 <setting id="gate.ratio" type="number"><level>0</level><default>1.5</default><control type="slider" format="number"/><constraints><minimum>0</minimum><maximum>10</maximum><step>0.5</step></constraints></setting>
 <setting id="gate.text" type="string"><level>0</level><default>initial</default><control type="edit" format="string"/></setting>
 <setting id="gate.list" type="list[integer]"><level>0</level><default>2|4</default><control type="list" format="integer"/><constraints><delimiter>|</delimiter><minimumitems>2</minimumitems><maximumitems>3</maximumitems><minimum>1</minimum><maximum>9</maximum></constraints></setting>
 </group></category></section></settings>)xml";
constexpr char values[]=R"xml(<settings version="2"><setting id="gate.enabled">false</setting><setting id="gate.level">5</setting><setting id="gate.ratio">2.5</setting><setting id="gate.text">loaded &amp; text</setting><setting id="gate.list">3|5</setting></settings>)xml";
struct Creator final:CSettingControlCreator {};
struct Observer final:ISettingCallback,ISettingsHandler
{
  std::vector<std::string> events;
  int loads=0,loaded=0,unloaded=0,cleared=0;
  bool OnSettingsLoading()override{++loads;return true;}
  void OnSettingsLoaded()override{++loaded;}
  void OnSettingsUnloaded()override{++unloaded;}
  void OnSettingsCleared()override{++cleared;}
  bool OnSettingChanging(const std::shared_ptr<const CSetting>& s)override{events.push_back("before:"+s->GetId()+":"+s->ToString());return true;}
  void OnSettingChanged(const std::shared_ptr<const CSetting>& s)override{events.push_back("after:"+s->GetId()+":"+s->ToString());}
};
struct Fixture final:CSettingsBase
{
  Creator creator;
  Observer observer;
  std::vector<std::string> hooks;
  std::string saved;
  ~Fixture()override{Uninitialize();}
  bool Load()override
  {
    CXBMCTinyXML xml;
    static_cast<TiXmlDocument&>(xml).Parse(values);
    bool updated=false;
    return !xml.Error()&&LoadValuesFromXml(xml,updated)&&!updated;
  }
  bool Save()override
  {
    // Fixture concreto in memoria: usa il serializzatore autentico del manager.
    // CSettingsBase::SaveValuesToXml (charset detection) resta non collegato.
    CSettingsValueXmlSerializer serializer;
    return GetSettingsManager()->Save(&serializer,saved);
  }
  bool LoadHidden()
  {
    TiXmlDocument xml;xml.Parse("<settings version=\"2\"><setting id=\"gate.level\">8</setting></settings>");
    return !xml.Error()&&LoadHiddenValuesFromXml(xml.RootElement());
  }
  bool WrongRoot()
  {
    CXBMCTinyXML xml;static_cast<TiXmlDocument&>(xml).Parse("<wrong/>");
    bool updated=false;return LoadValuesFromXml(xml,updated);
  }
protected:
  void InitializeSettingTypes()override{hooks.push_back("types");}
  void InitializeControls()override
  {
    hooks.push_back("controls");
    for(const char* type:{"toggle","spinner","slider","edit","list"})GetSettingsManager()->RegisterSettingControl(type,&creator);
  }
  void InitializeOptionFillers()override{hooks.push_back("fillers");}
  void InitializeConditions()override{hooks.push_back("conditions");}
  bool InitializeDefinitions()override
  {
    hooks.push_back("definitions");
    CXBMCTinyXML xml;static_cast<TiXmlDocument&>(xml).Parse(definition);
    return !xml.Error()&&InitializeDefinitionsFromXml(xml);
  }
  void InitializeVisibility()override{hooks.push_back("visibility");}
  void InitializeDefaults()override{hooks.push_back("defaults");}
  void InitializeISettingsHandlers()override{hooks.push_back("handlers");GetSettingsManager()->RegisterSettingsHandler(&observer);}
  void InitializeISubSettings()override{hooks.push_back("subsettings");}
  void InitializeISettingCallbacks()override{hooks.push_back("callbacks");RegisterCallback(&observer,{"gate.enabled","gate.level","gate.ratio","gate.text","gate.list"});}
  void UninitializeOptionFillers()override{hooks.push_back("unfillers");}
  void UninitializeConditions()override{hooks.push_back("unconditions");}
  void UninitializeISettingCallbacks()override{hooks.push_back("uncallbacks");UnregisterCallback(&observer);}
  void UninitializeISubSettings()override{hooks.push_back("unsubsettings");}
  void UninitializeISettingsHandlers()override{hooks.push_back("unhandlers");GetSettingsManager()->UnregisterSettingsHandler(&observer);}
};
bool gate()
{
  Fixture f;
  if(f.IsInitialized()||f.IsLoaded()||!f.Initialize()||!f.IsInitialized()||f.Initialize()||
     f.hooks!=std::vector<std::string>{"types","controls","fillers","conditions","definitions","visibility","defaults","handlers","subsettings","callbacks"}||
     !f.GetBool("gate.enabled")||f.GetInt("gate.level")!=4||f.GetNumber("gate.ratio")!=1.5||
     f.GetString("gate.text")!="initial"||f.GetList("gate.list").size()!=2||
     f.GetSections().size()!=1||!f.GetSection("gate")||f.GetSetting("")||f.GetSection(""))return false;
  SAY("KODI_WIIU_SETTINGS_BASE_INIT hooks=10 reinit_rejected=1 defaults=5 sections=1 empty_rejected=1");
  if(f.WrongRoot()||!f.Load()||f.observer.loads!=1||f.observer.loaded!=1||
     !f.observer.events.empty()||f.GetBool("gate.enabled")||f.GetInt("gate.level")!=5||
     f.GetNumber("gate.ratio")!=2.5||f.GetString("gate.text")!="loaded & text"||
     f.GetList("gate.list").size()!=2||f.GetList("gate.list")[1].asInteger()!=5)return false;
  if(!f.LoadHidden()||f.observer.loads!=1||f.observer.loaded!=1||f.GetInt("gate.level")!=8||
     f.GetSetting("gate.level")->IsVisible()||!f.GetSetting("gate.text")->IsVisible()||!f.observer.events.empty())return false;
  f.SetLoaded();
  if(!f.IsLoaded()||f.Load())return false;
  SAY("KODI_WIIU_SETTINGS_BASE_LOAD wrong_root_rejected=1 values=5 handlers=1 hidden_no_event=1 hidden_only=1 loaded=1 second_rejected=1");
  if(!f.ToggleBool("gate.enabled")||!f.GetBool("gate.enabled")||!f.SetInt("gate.level",6)||
     f.SetInt("gate.level",99)||!f.SetNumber("gate.ratio",3.0)||!f.SetString("gate.text","A & <B>")||
     !f.SetList("gate.list",{CVariant(3),CVariant(7)})||f.SetList("gate.list",{CVariant("wrong"),CVariant(7)})||
     f.SetList("gate.text",{CVariant(1)})||!f.GetList("missing").empty()||
     f.GetInt("gate.level")!=6||f.GetList("gate.list")[1].asInteger()!=7||
     f.observer.events.size()!=10)return false;
  SAY("KODI_WIIU_SETTINGS_BASE_VALUES bool=1 int=1 number=1 string=1 list=1 invalid_rejected=1 callbacks=10");
  if(!f.Save()||f.saved.empty())return false;
  TiXmlDocument saved;saved.Parse(f.saved.c_str());
  if(saved.Error()||!saved.RootElement()||std::string(saved.RootElement()->Value())!="settings")return false;
  int count=0;bool escaped=false;
  for(auto e=saved.RootElement()->FirstChildElement("setting");e;e=e->NextSiblingElement("setting"))
  {
    ++count;
    if(e->Attribute("id")&&std::string(e->Attribute("id"))=="gate.text"&&e->GetText()&&std::string(e->GetText())=="A & <B>")escaped=true;
  }
  if(count!=5||!escaped)return false;
  SAY("KODI_WIIU_SETTINGS_BASE_SAVE fixture_real_serializer=1 parsed=1 values=5 escaped=1 charset_path_unlinked=1");
  if(!f.SetDefault("gate.level")||f.GetInt("gate.level")!=4)return false;
  f.SetDefaults();
  if(f.GetNumber("gate.ratio")!=1.5||f.GetString("gate.text")!="initial"||f.GetList("gate.list")[1].asInteger()!=4)return false;
  auto p=f.GetSetting("gate.level");std::weak_ptr<CSetting> weak=p;p.reset();
  f.Unload();if(f.IsLoaded()||f.observer.unloaded!=1||weak.expired())return false;
  f.Uninitialize();
  if(f.IsInitialized()||!weak.expired()||f.observer.cleared!=1||
     f.hooks.size()!=15||std::vector<std::string>(f.hooks.end()-5,f.hooks.end())!=
     std::vector<std::string>{"unfillers","unconditions","uncallbacks","unsubsettings","unhandlers"})return false;
  f.Uninitialize();if(f.hooks.size()!=15)return false;
  SAY("KODI_WIIU_SETTINGS_BASE_LIFETIME default=1 all_defaults=1 unload=1 uninit_hooks=5 clear=1 expired=1 idempotent=1");
  return true;
}
}
int main()
{
  #if defined(__WIIU__)
  WHBProcInit();
  #endif
  bool ok=!CServiceBroker::IsLoggingUp();
  if(ok)CServiceBroker::CreateLogging();
  if(ok)ok=CServiceBroker::IsLoggingUp()&&gate();
  if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
  spdlog::shutdown();
  if(ok)ok=!CServiceBroker::IsLoggingUp();
  REPORT("KODI_WIIU_SETTINGS_BASE_%s rc=%d (original bounded lifecycle)\n",ok?"PASS":"FAIL",ok?0:1);
  #if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  #endif
  return ok?0:1;
}
