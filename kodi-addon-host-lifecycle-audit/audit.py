#!/usr/bin/env python3
"""Read-only source boundary inventory for the real Kodi host lifecycle."""
import hashlib
from pathlib import Path
import subprocess
import sys
ROOT=Path(sys.argv[1]).resolve()
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
assert subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()==PIN
paths=[
 "xbmc/addons/binary-addons/AddonDll.cpp",
 "xbmc/addons/binary-addons/AddonDll.h",
 "xbmc/addons/binary-addons/DllAddon.h",
 "xbmc/addons/binary-addons/AddonInstanceHandler.cpp",
 "xbmc/addons/binary-addons/BinaryAddonManager.cpp",
 "xbmc/addons/interfaces/AddonBase.cpp",
 "xbmc/addons/interfaces/General.cpp",
 "xbmc/addons/interfaces/AudioEngine.cpp",
 "xbmc/addons/interfaces/Filesystem.cpp",
 "xbmc/addons/interfaces/Network.cpp",
 "xbmc/addons/interfaces/gui/General.cpp",
 "xbmc/addons/VFSEntry.cpp",
 "xbmc/DynamicDll.cpp","xbmc/SectionLoader.cpp",
 "xbmc/cores/DllLoader/SoLoader.cpp",
 "xbmc/ServiceManager.cpp","xbmc/application/Application.cpp",
 "xbmc/profiles/Profile.cpp","xbmc/profiles/ProfileManager.cpp",
 "xbmc/addons/kodi-dev-kit/include/kodi/AddonBase.h",
 "xbmc/addons/kodi-dev-kit/include/kodi/addon-instance/VFS.h",
]
src={}
for p in paths:
    data=(ROOT/p).read_bytes()
    # Read unmodified exact git object, never substitute a staged file.
    original=subprocess.check_output(["git","-C",str(ROOT),"show",PIN+":"+p])
    assert data==original,p
    src[p]=data.decode()
    print(hashlib.sha256(data).hexdigest(),p)
def between(path,start,end):
    s=src[path]; a=s.index(start); return s[a:s.index(end,a+len(start))]
def ordered(s, tokens):
    i=0
    for t in tokens:
        i=s.index(t,i)+len(t)
    return True
base="xbmc/addons/interfaces/AddonBase.cpp"
init=between(base,"bool Interface_Base::InitInterface","void Interface_Base::DeInitInterface")
deinit=between(base,"void Interface_Base::DeInitInterface","void Interface_Base::RegisterInterface")
services=["General","AudioEngine","Filesystem","Network","GUIGeneral"]
assert ordered(init,["new AddonToKodiFuncTable_Addon","new AddonToKodiFuncTable_kodi_addon",
                     "new KodiToAddonFuncTable_Addon"]+[f"Interface_{x}::Init(" for x in services])
assert ordered(deinit,[f"Interface_{x}::DeInit(" for x in reversed(services)]+
                     ["delete addonInterface.toKodi->kodi_addon","delete addonInterface.toKodi;",
                      "delete addonInterface.toAddon;","addonInterface = {};"])
dll="xbmc/addons/binary-addons/AddonDll.cpp"
create=between(dll,"ADDON_STATUS CAddonDll::Create(","void CAddonDll::Destroy()")
assert ordered(create,["LoadDll()","CheckAPIVersion(id)","Interface_Base::InitInterface(",
                       "m_pDll->Create(","m_interface.toAddon->create","m_initialized = true"])
destroy=between(dll,"void CAddonDll::Destroy()","ADDON_STATUS CAddonDll::CreateInstance")
assert ordered(destroy,["m_interface.toAddon->destroy(","m_pDll->Unload()",
                         "Interface_Base::DeInitInterface(","delete m_pDll","m_initialized = false"])
instance=between(dll,"ADDON_STATUS CAddonDll::CreateInstance","void CAddonDll::DestroyInstance")
assert ordered(instance,["Create(instance)","CheckAPIVersion(instance->info->type)",
                          "m_interface.toAddon->create_instance","m_usedInstances"])
vfs="xbmc/addons/VFSEntry.cpp"
ctor=between(vfs,"CVFSEntry::CVFSEntry","CVFSEntry::~CVFSEntry")
assert ordered(ctor,["IAddonInstanceHandler(ADDON_INSTANCE_VFS","new AddonInstance_VFSEntry",
                      "new AddonProps_VFSEntry","new KodiToAddonFuncTable_VFSEntry",
                      "new AddonToKodiFuncTable_VFSEntry","CreateInstance()"])
dtor=between(vfs,"CVFSEntry::~CVFSEntry","void* CVFSEntry::Open")
assert ordered(dtor,["DestroyInstance()","delete m_ifc.vfs->toAddon","delete m_ifc.vfs->toKodi",
                      "delete m_ifc.vfs->props","delete m_ifc.vfs"])
manager="xbmc/ServiceManager.cpp"
stage2=between(manager,"bool CServiceManager::InitStageTwo","bool CServiceManager::InitStageThree")
assert ordered(stage2,["CDatabaseManager","CBinaryAddonManager","CAddonMgr","m_addonMgr->Init()",
                        "CVFSAddonCache","m_vfsAddonCache->Init()","init_level = 2"])
app="xbmc/application/Application.cpp"
create_app=between(app,"bool CApplication::Create()","bool CApplication::CreateGUI()")
assert ordered(create_app,["RegisterSettings()","InitStageOne()","avformat_network_init()",
                            "settingsComponent->Load()","CreateProfileFolders()","InitStageTwo("])
profile="xbmc/profiles/Profile.cpp"
assert all(x in src[profile] for x in ["CProfile::Load(","CProfile::Save(","XMLUtils::GetInt","XMLUtils::GetPath","XMLUtils::SetPath"])
pm=src["xbmc/profiles/ProfileManager.cpp"]
assert "CFile::Delete(file);" in pm and "special://masterprofile/" in pm
print("KODI_ADDON_HOST_SOURCE_AUDIT_PASS files=21 original_callback_services=5 no_execution=1")
