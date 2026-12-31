/* Kodi settings/lib originale: XML in memoria, callback reali, nessuna rete. */
#include "settings/lib/SettingsManager.h"
#include "settings/lib/ISettingsHandler.h"
#include "utils/XMLUtils.h"
#include "threads/SharedSection.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <tinyxml.h>
#include <tinyxml2.h>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <string>
#include <thread>
#include <vector>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
#define REPORT OSReport
#else
#define REPORT std::printf
#endif
namespace {
constexpr char definitions[]=R"xml(<settings version="2">
<section id="gate"><category id="general"><group id="1">
<setting id="gate.enabled" type="boolean"><level>4</level><default>YeS</default></setting>
<setting id="gate.level" type="integer"><level>4</level><default>4</default><constraints><minimum>0</minimum><step>1</step><maximum>10</maximum></constraints></setting>
<setting id="gate.ratio" type="number"><level>4</level><default>1.5</default><constraints><minimum>0</minimum><step>0.5</step><maximum>10</maximum></constraints></setting>
<setting id="gate.name" type="string"><level>4</level><constraints><allowempty>false</allowempty></constraints><default urlencoded="yes">A%20B%26C</default></setting>
</group></category></section></settings>)xml";
constexpr char values[]=R"xml(<settings version="2">
<setting id="gate.enabled">false</setting><setting id="gate.level">5</setting>
<setting id="gate.ratio">2.0</setting><setting id="gate.name">loaded &amp; text</setting>
</settings>)xml";
constexpr char references[]=R"xml(<settings version="2"><section id="gate"><category id="general"><group id="1">
<setting id="gate.before" type="boolean"><level>4</level><default>true</default></setting>
<setting reference="gate.before" type="boolean"><level>4</level><default>true</default></setting>
</group></category></section></settings>)xml";

struct Observer final:public ISettingCallback,public ISettingsHandler
{
    std::vector<std::string> events;
    bool allowLoad=false;
    int loading=0,loaded=0,unloaded=0,cleared=0;
    bool OnSettingsLoading()override{++loading;return allowLoad;}
    void OnSettingsLoaded()override{++loaded;}
    void OnSettingsUnloaded()override{++unloaded;}
    void OnSettingsCleared()override{++cleared;}
    bool OnSettingChanging(const std::shared_ptr<const CSetting>& s)override
    {
        events.push_back("before:"+s->GetId()+":"+s->ToString());
        return !(s->GetId()=="gate.level"&&s->ToString()=="7");
    }
    void OnSettingChanged(const std::shared_ptr<const CSetting>& s)override
    {events.push_back("after:"+s->GetId()+":"+s->ToString());}
};
bool xml_gate()
{
    const char* xml="<r><flag>YeS</flag><count>42</count><ratio>1.5</ratio><name urlencoded=\"yes\">A%20B%26C</name><entity>a&amp;b</entity></r>";
    TiXmlDocument t1;t1.Parse(xml);
    tinyxml2::XMLDocument t2;
    if(t1.Error()||!t1.RootElement()||t2.Parse(xml)!=tinyxml2::XML_SUCCESS||!t2.RootElement())return false;
    bool b1=false,b2=false;int i1=0,i2=0;double d1=0,d2=0;std::string s1,s2;
    if(!XMLUtils::GetBoolean(t1.RootElement(),"flag",b1)||!XMLUtils::GetBoolean(t2.RootElement(),"flag",b2)||!b1||!b2||
       !XMLUtils::GetInt(t1.RootElement(),"count",i1)||!XMLUtils::GetInt(t2.RootElement(),"count",i2)||i1!=42||i2!=42||
       !XMLUtils::GetDouble(t1.RootElement(),"ratio",d1)||!XMLUtils::GetDouble(t2.RootElement(),"ratio",d2)||d1!=1.5||d2!=1.5||
       !XMLUtils::GetString(t1.RootElement(),"name",s1)||!XMLUtils::GetString(t2.RootElement(),"name",s2)||s1!="A B&C"||s2!=s1||
       XMLUtils::GetString(t1.RootElement(),"entity")!="a&b"||XMLUtils::GetString(t2.RootElement(),"entity")!="a&b")
        return false;
    TiXmlDocument bad1;bad1.Parse("<r><x></r>");
    tinyxml2::XMLDocument bad2;
    if(!bad1.Error()||bad2.Parse("<r><x></r>")==tinyxml2::XML_SUCCESS)return false;
    REPORT("KODI_WIIU_SETTINGS_XML tinyxml1=1 tinyxml2=1 bool=1 integer=42 number=1.5 urlencode=1 entity=1 malformed_rejected=1\n");
    return true;
}
bool shared_gate()
{
    CSharedSection lock;
    bool exclusive_rejected=false;
    std::atomic<bool> started{false},writer{false};
    std::shared_lock<CSharedSection> r(lock);
    exclusive_rejected=!lock.try_lock();
    if(!exclusive_rejected)lock.unlock();
    std::shared_lock<CSharedSection> r2(lock);
    std::thread t([&]{
        started.store(true);
        std::unique_lock<CSharedSection> w(lock);
        writer.store(true);
    });
    for(int i=0;i<1000&&!started.load();++i)std::this_thread::sleep_for(std::chrono::milliseconds(1));
    std::this_thread::sleep_for(std::chrono::milliseconds(10));
    const bool waiting=started.load()&&!writer.load();
    r.unlock();
    std::this_thread::sleep_for(std::chrono::milliseconds(10));
    const bool still_waiting=!writer.load();
    r2.unlock();
    t.join();
    if(!exclusive_rejected||!waiting||!still_waiting||!writer.load()||!lock.try_lock())return false;
    lock.unlock();
    REPORT("KODI_WIIU_SETTINGS_SHARED read2=1 exclusive_rejected=1 writer_waited=1 last_reader_wakeup=1 joined=1 reuse=1\n");
    return true;
}
bool settings_gate()
{
    Observer o;
    CSettingsManager m;
    TiXmlDocument bad;bad.Parse(references);
    if(bad.Error()||m.Initialize(bad.RootElement())||m.IsInitialized()||m.GetSetting("gate.before"))return false;
    if(!o.events.empty())return false;
    REPORT("KODI_WIIU_SETTINGS_REFERENCE rejected=1 no_partial_state=1 no_uuid=1\n");
    TiXmlDocument definition;definition.Parse(definitions);
    if(definition.Error()||!m.Initialize(definition.RootElement()))return false;
    m.SetInitialized();
    if(!m.IsInitialized()||m.IsLoaded()||!m.GetBool("gate.enabled")||m.GetInt("gate.level")!=4||
       m.GetNumber("gate.ratio")!=1.5||m.GetString("gate.name")!="A B&C")return false;
    auto setting=m.GetSetting("gate.level");
    if(!setting||setting->GetType()!=SettingType::Integer||setting->IsReference())return false;
    std::weak_ptr<CSetting> weak=setting;setting.reset();
    REPORT("KODI_WIIU_SETTINGS_DEFAULTS bool=1 integer=4 number=1.5 string_decoded=1 internal=1\n");
    m.RegisterSettingsHandler(&o);
    m.RegisterCallback(&o,{"gate.enabled","gate.level","gate.ratio","gate.name"});
    TiXmlDocument v;v.Parse(values);
    bool updated=false;
    if(v.Error()||m.Load(v.RootElement(),updated)||o.loading!=1||o.loaded!=0||m.GetInt("gate.level")!=4)
        return false;
    o.allowLoad=true;
    std::map<std::string,SettingPtr> loaded;
    if(!m.Load(v.RootElement(),updated,true,&loaded)||updated||loaded.size()!=4||
       o.loading!=2||o.loaded!=1||m.GetBool("gate.enabled")||m.GetInt("gate.level")!=5||
       m.GetNumber("gate.ratio")!=2.0||m.GetString("gate.name")!="loaded & text"||!o.events.empty())return false;
    loaded.clear();m.SetLoaded();
    if(!m.IsLoaded())return false;
    REPORT("KODI_WIIU_SETTINGS_LOAD veto=1 loaded=4 handler_before=2 handler_after=1 values=1 no_change_callbacks=1\n");
    if(!m.SetInt("gate.level",6)||m.GetInt("gate.level")!=6||m.SetInt("gate.level",7)||
       m.GetInt("gate.level")!=6||m.SetInt("gate.level",99)||!m.SetInt("gate.level",6)||
       m.SetBool("gate.level",true)||m.SetInt("missing.id",1))return false;
    const std::vector<std::string> expected1{"before:gate.level:6","after:gate.level:6","before:gate.level:7","before:gate.level:6"};
    if(o.events!=expected1)return false;
    REPORT("KODI_WIIU_SETTINGS_VETO accepted=1 veto=1 rollback=1 range_rejected=1 wrong_type_rejected=1 missing_rejected=1 exact_callbacks=4\n");
    if(!m.SetBool("gate.enabled",true)||!m.GetBool("gate.enabled")||
       m.SetString("gate.name","")||!m.SetString("gate.name","other")||m.GetString("gate.name")!="other"||
       !m.SetNumber("gate.ratio",2.5)||m.GetNumber("gate.ratio")!=2.5||m.SetNumber("gate.ratio",11.0))
        return false;
    auto expected2=expected1;
    expected2.insert(expected2.end(),{"before:gate.enabled:true","after:gate.enabled:true",
        "before:gate.name:other","after:gate.name:other","before:gate.ratio:2.5","after:gate.ratio:2.5"});
    if(o.events!=expected2)return false;
    REPORT("KODI_WIIU_SETTINGS_VALUES bool=1 string=1 empty_rejected=1 number=2.5 range_rejected=1 exact_callbacks=10\n");
    m.UnregisterCallback(&o);
    if(!m.SetInt("gate.level",8)||m.GetInt("gate.level")!=8||o.events!=expected2)return false;
    m.Unload();
    if(m.IsLoaded()||o.unloaded!=1||!m.GetBool("gate.enabled")||m.GetInt("gate.level")!=4||
       m.GetNumber("gate.ratio")!=1.5||m.GetString("gate.name")!="A B&C"||o.events!=expected2||weak.expired())return false;
    m.Clear();
    if(m.IsInitialized()||m.GetSetting("gate.level")||o.cleared!=1||!weak.expired())return false;
    m.UnregisterSettingsHandler(&o);
    REPORT("KODI_WIIU_SETTINGS_LIFETIME unregister=1 unload=1 defaults_restored=1 clear=1 expired=1\n");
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
    if(ok)ok=CServiceBroker::IsLoggingUp()&&xml_gate()&&shared_gate()&&settings_gate();
    if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
    spdlog::shutdown();
    if(ok)ok=!CServiceBroker::IsLoggingUp();
    REPORT("KODI_WIIU_SETTINGS_%s rc=%d (original generic settings-lib, diagnostic UUID guard)\n",ok?"PASS":"FAIL",ok?0:1);
#if defined(__WIIU__)
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
#endif
    return ok?0:1;
}
