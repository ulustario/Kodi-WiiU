#!/usr/bin/env python3
"""Stage diagnostico settings/lib originale; riferimenti UUID esplicitamente non supportati."""
import argparse
import hashlib
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
PIN="a3a448d26b8d560a65655dab2cd122994dc4e146"
BLOBS={
    "xbmc/settings/lib/ISetting.cpp": "a836f990f4a0ebf95f18704d3744f9d5b8da5cc3",
    "xbmc/settings/lib/ISettingControl.cpp": "3fc51a5614456ce288121da140301bb418453baf",
    "xbmc/settings/lib/Setting.cpp": "0802dd8d23009bf1d187a3a79f3621f570496827",
    "xbmc/settings/lib/SettingCategoryAccess.cpp": "4640586c7c4a9aa5ee4571ed18063fd352b533b2",
    "xbmc/settings/lib/SettingConditions.cpp": "7146834f742b803b5c6a09b2bfb7f4d03545de4e",
    "xbmc/settings/lib/SettingDependency.cpp": "e3122da318a464ce593b4b392aa25a1c4179cb37",
    "xbmc/settings/lib/SettingRequirement.cpp": "5ba81abd87d5a43a907ae50f40925375ba61b886",
    "xbmc/settings/lib/SettingSection.cpp": "ff3302c2bbccdc55ec51076b3dec26628e07c3a5",
    "xbmc/settings/lib/SettingsManager.cpp": "40db18fd9a830d53c71c84bf8042883cc8a898c6",
    "xbmc/settings/lib/SettingUpdate.cpp": "0201aab607416a1485f33d33ed9c1ccf384dc2d1",
    "xbmc/settings/lib/ISetting.h": "8a40fe32a879711e54a55694e562d7851be57d26",
    "xbmc/settings/lib/ISettingCallback.h": "00fc428c8b45400c417773dd3e409c1a4ba5bc14",
    "xbmc/settings/lib/ISettingControl.h": "293d5adbb8a8b168004d0513a1f7b8a25b0f946e",
    "xbmc/settings/lib/ISettingControlCreator.h": "2f77e1cacfa7c3fdb6820885f2fa3bf72302213c",
    "xbmc/settings/lib/ISettingCreator.h": "e951c85878a6285c3f8a8f57d630923ae0c543c7",
    "xbmc/settings/lib/ISettingsHandler.h": "466b55af65b958fb70ce425358b6f6d951f4f03f",
    "xbmc/settings/lib/ISettingsValueSerializer.h": "94bf6640562535ea37b9c06657e98be0eeaa6ec2",
    "xbmc/settings/lib/Setting.h": "9e3ed3fb9d405a67572f5b95fe99a1ba70544f26",
    "xbmc/settings/lib/SettingCategoryAccess.h": "5d4ceb8509d3cd7b8f5617aa68510f6ed2d0ec9f",
    "xbmc/settings/lib/SettingConditions.h": "aee2c0614c0d06c5499cdba979dd757bba998ee0",
    "xbmc/settings/lib/SettingDefinitions.h": "ae18347760e2204911c36124f58c0778fc8d23ec",
    "xbmc/settings/lib/SettingDependency.h": "5cb34db5740314e7aa4d66554876aa69f6bf279a",
    "xbmc/settings/lib/SettingLevel.h": "db8e2b57b38848a4d9761a01718f77f9d9ce0406",
    "xbmc/settings/lib/SettingRequirement.h": "f8357a576d19c30e4e2fac4ce96ffcdaba964e03",
    "xbmc/settings/lib/SettingSection.h": "5c56e1d5b1cb37aa6b0182b0e7d69a92ffb65cdf",
    "xbmc/settings/lib/SettingsManager.h": "f83147ca0e76cc4b9211ca396a3b33a7a0903081",
    "xbmc/settings/lib/SettingType.h": "56838abbd3097d8ceb95989673992ea82ac7556d",
    "xbmc/settings/lib/SettingUpdate.h": "65c3e860ca57540635ed48b23943054ffc110c7c",
    "xbmc/utils/BooleanLogic.h": "03551345fabd2a0c28e66ddc67c7ea123ba586ca",
    "xbmc/utils/BooleanLogic.cpp": "f58a05b98719d05c46870782009a75134342ea83",
    "xbmc/utils/IXmlDeserializable.h": "edeec25c136095041a1aa4313f6273e3f9125c77",
    "xbmc/utils/XBMCTinyXML.h": "2f4e1888da1963904cd7b6336d0c510ec3167be2",
    "xbmc/utils/XMLUtils.h": "4e5b78ca707aef5725f2c5de8b81e2731a2ca3fe",
    "xbmc/utils/XMLUtils.cpp": "19844fe1243cbcf20d6cf538bf3879cd2ec0d1c0",
    "xbmc/utils/StringUtils.h": "65471f9725001d870797cfb0c56e9c3bc05d17da",
    "xbmc/utils/StringUtils.cpp": "2c77e58ebd70a151a6739fb5227a2bd8d72243cd",
    "xbmc/URL.h": "ae84335cc74ff3348bedd39c94fa48b407259e5d",
    "xbmc/URL.cpp": "99b661e36f835d696f29bc18c6d5541d322843f4",
    "xbmc/utils/UrlOptions.h": "1fa7ac60cfbfd15deb9baf94e1ae244c4984882f",
    "xbmc/utils/Variant.h": "0332048126305f3240fde3373c7f09454737feeb",
    "xbmc/utils/Variant.cpp": "dcf4f786afc66fd3c2491c7a1b18ebdb73edc972",
    "xbmc/threads/SharedSection.h": "dce371d3b25b0ba4e8b8540d192bb463df69fb7b",
    "xbmc/threads/Condition.h": "3738352bf2b265aa7c675ced1830a580b7a47766",
    "xbmc/threads/CriticalSection.h": "5aaf8aa5892f110cce2415bb5525fd647beeecd9",
    "xbmc/threads/Lockables.h": "18509b14d8cc5393eb2288f018214a7125b8bf25",
    "xbmc/platform/posix/threads/RecursiveMutex.h": "eed0fb2d6a36b4fa334c9c9f333e630d334e1058",
    "xbmc/platform/posix/threads/RecursiveMutex.cpp": "19a940e518bca78d3669c63460db21e95e63d647",
    "tools/depends/target/tinyxml/Makefile": "ed2989f2c3f3283a86d7271df45d7408899c4205",
    "tools/depends/target/tinyxml2/TINYXML2-VERSION": "5e28281cdf3aff05cfe104c806dd46ae6b4b44f0"
}

NAMES=("ISetting","ISettingControl","Setting","SettingCategoryAccess","SettingConditions",
       "SettingDependency","SettingRequirement","SettingSection","SettingsManager","SettingUpdate")
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
def exact(data,path,a,b,first,last,report):
    v=data[path].splitlines(keepends=True)[a-1:b]
    if len(v)!=b-a+1 or v[0].strip()!=first or v[-1].strip()!=last:
        raise ValueError(f"Range Kodi non corrispondente {path}:{a}-{b}")
    raw=b"".join(v)
    report.append(f"exact {path}:{a}-{b} sha256={hashlib.sha256(raw).hexdigest()}")
    return raw
def stage(data,host):
    report=[];out={}
    def get(path,a,b,first,last):
        return exact(data,path,a,b,first,last,report)+b"\n"
    def replace_one(raw,old,new,path):
        if raw.count(old)!=1:raise ValueError("Adaptation non corrispondente "+path)
        return raw.replace(old,new,1)
    for n in list(NAMES)+["BooleanLogic"]:
        path=("xbmc/settings/lib/"+n+".cpp") if n!="BooleanLogic" else "xbmc/utils/BooleanLogic.cpp"
        raw=data[path]
        old=b'#include "utils/log.h"\n'
        if old in raw:
            raw=replace_one(raw,old,b'#include "kodi_clog_original.h"\n',path)
            report.append("adapt include logger core "+path)
        if n=="SettingsManager":
            old=b"  auto sectionNode = root->FirstChild(SETTING_XML_ELM_SECTION);\n"
            new=b'''  // Gate diagnostico soltanto: non creare riferimenti senza provider UUID.
  // Prima di toccare sezioni/riferimenti, rifiutare l'intero documento.
  std::vector<const TiXmlNode*> pending{root};
  while (!pending.empty())
  {
    const TiXmlNode* candidate = pending.back();
    pending.pop_back();
    auto element = candidate->ToElement();
    if (element && StringUtils::EqualsNoCase(element->ValueStr(), SETTING_XML_ELM_SETTING) &&
        element->Attribute(SETTING_XML_ATTR_REFERENCE) != nullptr)
    {
      m_logger->error("settings reference requires UUID provider; diagnostic gate rejected");
      return false;
    }
    for (auto child = candidate->FirstChild(); child != nullptr; child = child->NextSibling())
      pending.push_back(child);
  }
'''+old
            raw=replace_one(raw,old,new,path)
            report.append("adapt diagnostic fail-closed reference XML before parse "+path)
        if n=="SettingSection":
            old=b"          if (isReference)\n            setting->MakeReference();\n"
            new=b'''          if (isReference)
          {
            s_logger->error("settings reference requires UUID provider; diagnostic gate rejected");
            return false;
          }
'''
            raw=replace_one(raw,old,new,path)
            report.append("adapt diagnostic guard at only MakeReference call "+path)
        out[n+".cpp"]=raw
        report.append(f"stage {n}.cpp sha256={hashlib.sha256(raw).hexdigest()}")
    # CSetting::MakeReference remains exact, with unresolved unsupported UUID
    # dependency in its unused function section; link GC must discard it.
    if out["Setting.cpp"].count(b"StringUtils::CreateUUID()")!=1:
        raise ValueError("Original MakeReference non corrispondente")
    su="xbmc/utils/StringUtils.cpp"
    xu="xbmc/utils/XMLUtils.cpp"
    url="xbmc/URL.cpp"
    util=b'''#include "utils/StringUtils.h"
#include "utils/XMLUtils.h"
#include "URL.h"
#include <algorithm>
#include <cassert>
#include <cstring>
#include <cctype>
#include <cstdlib>
#include <iterator>
#include <charconv>
#include <system_error>
namespace {
'''+get(su,76,79,b"[[nodiscard]] constexpr char ToLowerAscii(char c)",b"}")+b"}\n"
    util+=get(su,93,93,b'const std::string StringUtils::Empty = "";',b'const std::string StringUtils::Empty = "";')
    util+=get(su,373,377,b"template<typename Str, typename Fn>",b"}")
    util+=get(su,403,408,b"std::string StringUtils::ToLower(const std::string& str)",b"}")
    util+=get(su,417,420,b"void StringUtils::ToLower(std::string &str)",b"}")
    util+=get(su,452,504,b"bool StringUtils::EqualsNoCase(const std::string &str1, const std::string &str2)",b"}")
    util+=get(su,512,523,b"std::string StringUtils::Mid(const std::string &str, size_t first, size_t count /* = string::npos */)",b"}")
    util+=get(su,700,810,b"bool StringUtils::StartsWith(const std::string &str1, const std::string &str2)",b"}")
    util+=get(su,1550,1565,b"bool StringUtils::IsInteger(const std::string& str)",b"}")
    util+=get(xu,95,111,b"bool XMLUtils::GetInt(const TiXmlNode* pRootNode, const char* strTag, int& iIntValue)",b"}")
    util+=get(xu,138,154,b"bool XMLUtils::GetDouble(const TiXmlNode* root, const char* tag, double& value)",b"}")
    util+=get(xu,208,296,b"bool XMLUtils::GetBoolean(const TiXmlNode* pRootNode, const char* strTag, bool& bBoolValue)",b"}")
    util+=get(url,652,688,b"std::string CURL::Decode(std::string_view strURLData)",b"}")
    out["kodi_settings_utils.cpp"]=util
    report.append("stage original util sha256="+hashlib.sha256(util).hexdigest())
    out["Variant.cpp"]=data["xbmc/utils/Variant.cpp"]
    report.append("stage original Variant.cpp sha256="+hashlib.sha256(out["Variant.cpp"]).hexdigest())
    mutex=data["xbmc/platform/posix/threads/RecursiveMutex.cpp"]
    if not host:
        mutex=replace_one(mutex,b"#if !defined(TARGET_ANDROID)\n",b"#if !defined(TARGET_ANDROID) && !defined(__WIIU__)\n","RecursiveMutex.cpp")
        report.append("adapt known Wii U priority-protocol guard only")
    out["kodi_settings_mutex.cpp"]=mutex
    report.append("stage mutex sha256="+hashlib.sha256(mutex).hexdigest())
    return out,report
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path);parser.add_argument("stage",type=Path)
    parser.add_argument("--host",action="store_true")
    args=parser.parse_args();src=args.source.resolve();dest=args.stage.resolve()
    rev=subprocess.check_output(["git","-c","safe.directory="+str(src),"-C",str(src),"rev-parse","HEAD"],text=True).strip()
    if rev!=PIN:raise ValueError("Kodi source non corrispondente")
    data={}
    for path,sha in BLOBS.items():
        raw=(src/path).read_bytes()
        if blob(raw)!=sha:raise ValueError("Blob non corrispondente "+path)
        data[path]=raw
    files,report=stage(data,args.host)
    dest.mkdir(parents=True,exist_ok=True)
    for path,raw in files.items():(dest/path).write_bytes(raw)
    lines=["source="+PIN]+[f"blob {h} {k}" for k,h in BLOBS.items()]+report
    lines += ["Original settings/lib full source; only two diagnostic no-UUID reference guards and real CLog include routing, original MakeReference untouched and must be GC-discarded.",
              "Selected genuine XMLUtils/StringUtils/CURL bodies; no full SettingsComponent or fake UUID provider."]
    (dest/"settings-source-proof.txt").write_text("\n".join(lines)+"\n")
    print("KODI_WIIU_SETTINGS_SOURCE_STAGE_PASS")
if __name__=="__main__":
    main()
