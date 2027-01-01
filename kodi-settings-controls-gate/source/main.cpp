/* Gate host diagnostico: controlli, liste e serializzatore Kodi originali. */
#include "settings/SettingControl.h"
#include "settings/SettingUtils.h"
#include "settings/SettingsValueXmlSerializer.h"
#include "settings/lib/SettingsManager.h"
#include "settings/lib/ISettingsHandler.h"
#include "utils/Variant.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <tinyxml.h>
#include <cstdio>
#include <map>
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
struct Creator final: CSettingControlCreator {};
struct SaveObserver final: ISettingsHandler {
    mutable int before=0,after=0;
    bool allow=false;
    bool OnSettingsSaving()const override{++before;return allow;}
    void OnSettingsSaved()const override{++after;}
};
const std::vector<std::string> types={"toggle","spinner","edit","button","list","slider","range","title","label","colorbutton"};
bool control_gate(Creator& creator)
{
    for(const auto& type:types)
    {
        auto c=creator.CreateControl(type);
        if(!c||c->GetType()!=type)return false;
    }
    if(creator.CreateControl("unsupported")||!creator.CreateControl("SPINNER"))return false;
    SAY("KODI_WIIU_SETTINGS_CONTROLS_CREATE types=10 casefold=1 unsupported=1");
    TiXmlDocument doc;
    doc.Parse(R"xml(<controls>
      <control type="edit" format="STRING" delayed="true"><hidden>true</hidden><verifynew>true</verifynew><heading>42</heading></control>
      <control type="slider" format="percentage"><popup>true</popup><heading>43</heading></control>
      <control type="range" format="integer"><formatlabel value="123">456</formatlabel></control>
      <control type="button" format="action"><close>true</close><data>a&amp;b</data><hidevalue>true</hidevalue></control>
      <control type="list" format="integer"><multiselect>true</multiselect><addbuttonlabel>99</addbuttonlabel></control>
      <control type="title"><separatorposition>top</separatorposition><hideseparator>true</hideseparator></control>
    </controls>)xml");
    if(doc.Error())return false;
    std::map<std::string,std::shared_ptr<ISettingControl>> controls;
    for(auto e=doc.RootElement()->FirstChildElement("control");e;e=e->NextSiblingElement("control"))
    {
        auto c=creator.CreateControl(e->Attribute("type"));
        if(!c||!c->Deserialize(e))return false;
        controls.emplace(c->GetType(),c);
    }
    auto edit=std::dynamic_pointer_cast<CSettingControlEdit>(controls["edit"]);
    auto slider=std::dynamic_pointer_cast<CSettingControlSlider>(controls["slider"]);
    auto range=std::dynamic_pointer_cast<CSettingControlRange>(controls["range"]);
    auto button=std::dynamic_pointer_cast<CSettingControlButton>(controls["button"]);
    auto list=std::dynamic_pointer_cast<CSettingControlList>(controls["list"]);
    auto title=std::dynamic_pointer_cast<CSettingControlTitle>(controls["title"]);
    if(!edit||edit->GetFormat()!="string"||!edit->GetDelayed()||!edit->IsHidden()||!edit->VerifyNewValue()||edit->GetHeading()!=42||
       !slider||!slider->UsePopup()||slider->GetHeading()!=43||slider->GetFormatString()!="{} %"||
       !range||range->GetFormatLabel()!=456||range->GetValueFormatLabel()!=123||
       !button||!button->CloseDialog()||!button->HideValue()||button->GetActionData()!="a&b"||
       !list||!list->CanMultiSelect()||list->GetAddButtonLabel()!=99||
       !title||!title->IsSeparatorHidden()||title->IsSeparatorBelowLabel())return false;
    SAY("KODI_WIIU_SETTINGS_CONTROLS_METADATA edit=1 slider=1 range=1 button=1 list=1 title=1");
    TiXmlDocument bad1,bad2;bad1.Parse("<control format=\"bogus\"/>");bad2.Parse("<control format=\"integer\" delayed=\"bogus\"/>");
    if(creator.CreateControl("slider")->Deserialize(bad1.RootElement())||
       creator.CreateControl("slider")->Deserialize(bad2.RootElement()))return false;
    SAY("KODI_WIIU_SETTINGS_CONTROLS_NEGATIVE invalid_format=1 invalid_delayed=1");
    return true;
}
constexpr char definition[]=R"xml(<settings version="2"><section id="gate"><category id="general"><group id="1">
 <setting id="gate.enabled" type="boolean"><level>0</level><default>true</default><control type="toggle" format="boolean"/></setting>
 <setting id="gate.text" type="string"><level>0</level><default>initial</default><control type="edit" format="string"/></setting>
 <setting id="gate.list" type="list[integer]"><level>0</level><default>2|4</default><control type="list" format="integer"><multiselect>true</multiselect></control><constraints><delimiter>|</delimiter><minimumitems>2</minimumitems><maximumitems>3</maximumitems><minimum>1</minimum><maximum>9</maximum><step>1</step></constraints></setting>
 <setting id="gate.action" type="action"><level>0</level><control type="button" format="action"/></setting>
 </group></category></section></settings>)xml";
bool init(CSettingsManager& m,Creator& creator)
{
    for(const auto& type:types)m.RegisterSettingControl(type,&creator);
    TiXmlDocument d;d.Parse(definition);
    if(d.Error()||!m.Initialize(d.RootElement()))return false;
    m.SetInitialized();return m.IsInitialized()&&m.GetSetting("gate.enabled")&&m.GetSetting("gate.text")&&m.GetSetting("gate.list")&&m.GetSetting("gate.action");
}
bool manager_gate(Creator& creator)
{
    SaveObserver obs;
    CSettingsManager m;
    if(!init(m,creator))return false;
    auto values=std::dynamic_pointer_cast<CSettingList>(m.GetSetting("gate.list"));
    auto control=values?std::dynamic_pointer_cast<CSettingControlList>(values->GetControl()):nullptr;
    if(!control||!control->CanMultiSelect()||values->GetElementType()!=SettingType::Integer||values->ToString()!="2|4")return false;
    auto old=CSettingUtils::GetList(values);
    if(old.size()!=2||!old[0].isInteger()||old[0].asInteger()!=2||old[1].asInteger()!=4||!CSettingUtils::FindIntInList(values,4))return false;
    SAY("KODI_WIIU_SETTINGS_CONTROLS_MANAGER visible=4 original_list=2 variant=1");
    const std::vector<CVariant> replacement{CVariant(3),CVariant(5),CVariant(7)};
    if(!CSettingUtils::SetList(values,replacement)||values->ToString()!="3|5|7"||!CSettingUtils::FindIntInList(values,7)||
       CSettingUtils::SetList(values,{CVariant(1)})||CSettingUtils::SetList(values,{CVariant(1),CVariant("wrong")})||
       CSettingUtils::SetList(values,{CVariant(1),CVariant(99)})||values->ToString()!="3|5|7"||
       !m.SetString("gate.text","A & <B>")||m.GetString("gate.text")!="A & <B>")return false;
    SAY("KODI_WIIU_SETTINGS_CONTROLS_LIST accepted=3 min_rejected=1 type_rejected=1 range_rejected=1 unchanged=1");
    CSettingsValueXmlSerializer serializer;
    m.RegisterSettingsHandler(&obs);
    std::string serialized;
    if(m.Save(&serializer,serialized)||obs.before!=1||obs.after!=0||!serialized.empty())return false;
    obs.allow=true;
    if(!m.Save(&serializer,serialized)||obs.before!=2||obs.after!=1||serialized.empty())return false;
    TiXmlDocument xml;xml.Parse(serialized.c_str());if(xml.Error()||!xml.RootElement())return false;
    std::map<std::string,TiXmlElement*> elems;
    for(auto e=xml.RootElement()->FirstChildElement("setting");e;e=e->NextSiblingElement("setting"))
        if(!e->Attribute("id")||!elems.emplace(e->Attribute("id"),e).second)return false;
    if(elems.size()!=3||!elems.count("gate.enabled")||!elems.count("gate.text")||!elems.count("gate.list")||elems.count("gate.action"))return false;
    auto e=elems.at("gate.enabled");
    if(!e->Attribute("default")||std::string(e->Attribute("default"))!="true"||!e->GetText()||std::string(e->GetText())!="true"||
       !elems.at("gate.text")->GetText()||std::string(elems.at("gate.text")->GetText())!="A & <B>"||
       !elems.at("gate.list")->GetText()||std::string(elems.at("gate.list")->GetText())!="3|5|7")return false;
    SAY("KODI_WIIU_SETTINGS_CONTROLS_SAVE veto=1 handler_before=2 handler_after=1 values=3 default_attr=1 action_omitted=1 escaped=1");
    CSettingsManager copy;
    bool updated=false;
    if(!init(copy,creator)||!copy.Load(xml.RootElement(),updated)||updated||
       copy.GetString("gate.text")!="A & <B>"||!copy.GetBool("gate.enabled")||
       copy.GetSetting("gate.list")->ToString()!="3|5|7")return false;
    m.UnregisterSettingsHandler(&obs);
    SAY("KODI_WIIU_SETTINGS_CONTROLS_ROUNDTRIP parsed=1 values=3 list=1 escaped=1");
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
    if(ok){Creator creator;ok=CServiceBroker::IsLoggingUp()&&control_gate(creator)&&manager_gate(creator);}
    if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
    spdlog::shutdown();
    if(ok)ok=!CServiceBroker::IsLoggingUp();
    REPORT("KODI_WIIU_SETTINGS_CONTROLS_%s rc=%d (original controls/list/XML serializer)\n",ok?"PASS":"FAIL",ok?0:1);
    #if defined(__WIIU__)
    WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
    #endif
    return ok?0:1;
}
