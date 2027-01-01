// SPDX-License-Identifier: GPL-2.0-or-later
#include "app_settings.hpp"
#include "settings/SettingsBase.h"
#include "settings/SettingControl.h"
#include "settings/lib/SettingsManager.h"
#include "utils/XBMCTinyXML.h"
namespace kodi_local_app {
namespace {
constexpr char definition[]=R"xml(<settings version="2"><section id="local"><category id="playback"><group id="1">
 <setting id="local.playback.enabled" type="boolean"><level>0</level><default>true</default><control type="toggle" format="boolean"/></setting>
 <setting id="local.playback.autoplay" type="boolean"><level>0</level><default>false</default><control type="toggle" format="boolean"/></setting>
 </group></category></section></settings>)xml";
constexpr char values[]=R"xml(<settings version="2"><setting id="local.playback.enabled">true</setting><setting id="local.playback.autoplay">false</setting></settings>)xml";
}
struct AppSettings::Impl final : CSettingsBase {
 struct Creator final : CSettingControlCreator {} creator;
 ~Impl() override { if(IsInitialized()) { if(IsLoaded()) Unload(); Uninitialize(); } }
 bool Load() override {
  CXBMCTinyXML xml;
  static_cast<TiXmlDocument&>(xml).Parse(values);
  bool updated=false;
  return !xml.Error()&&LoadValuesFromXml(xml,updated)&&!updated;
 }
 // Bootstrap con configurazione effimera: nessun percorso disco o profilo utente.
 bool Save() override {return false;}
protected:
 void InitializeSettingTypes() override {}
 void InitializeControls() override {GetSettingsManager()->RegisterSettingControl("toggle",&creator);}
 void InitializeOptionFillers() override {}
 void InitializeConditions() override {}
 bool InitializeDefinitions() override {
  CXBMCTinyXML xml; static_cast<TiXmlDocument&>(xml).Parse(definition);
  return !xml.Error()&&InitializeDefinitionsFromXml(xml);
 }
 void InitializeVisibility() override {}
 void InitializeDefaults() override {}
 void InitializeISettingsHandlers() override {}
 void InitializeISubSettings() override {}
 void InitializeISettingCallbacks() override {}
 void UninitializeOptionFillers() override {}
 void UninitializeConditions() override {}
 void UninitializeISettingCallbacks() override {}
 void UninitializeISubSettings() override {}
 void UninitializeISettingsHandlers() override {}
};
AppSettings::AppSettings()=default;
AppSettings::~AppSettings()=default;
bool AppSettings::Start() {
 if(m_impl)return false;
 auto p=std::make_unique<Impl>();
 if(!p->Initialize()||!p->IsInitialized()||!p->Load())return false;
 p->SetLoaded();
 if(!p->IsLoaded()||!p->GetBool("local.playback.enabled")||p->GetBool("local.playback.autoplay"))return false;
 m_impl=std::move(p); return true;
}
bool AppSettings::PlaybackEnabled() const {return m_impl&&m_impl->IsLoaded()&&m_impl->GetBool("local.playback.enabled");}
bool AppSettings::AutoPlay() const {return m_impl&&m_impl->IsLoaded()&&m_impl->GetBool("local.playback.autoplay");}
bool AppSettings::Stop() {
 if(!m_impl)return false;
 m_impl->Unload();
 if(m_impl->IsLoaded())return false;
 m_impl->Uninitialize();
 const bool clean=!m_impl->IsInitialized();
 m_impl.reset();return clean;
}
}
