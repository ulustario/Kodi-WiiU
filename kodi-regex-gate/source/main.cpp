/* CRegExp, CUtf8Utils e riparazione entità XML originali. Dati sintetici. */
#include "utils/RegExp.h"
#include "utils/Utf8Utils.h"
#include "utils/XBMCTinyXML.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <cstdio>
#include <string>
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
struct Xml final: CXBMCTinyXML { using CXBMCTinyXML::InternalParse; };
bool gate()
{
  if(!CRegExp::IsUtf8Supported()||!CRegExp::AreUnicodePropertiesSupported()||CRegExp::IsJitSupported()||
     std::string(PCRE::pcre_version()).find("8.45")!=0)return false;
  SAY("KODI_WIIU_PCRE_CONFIG version=8.45 utf8=1 unicode=1 jit=0");
  CRegExp regex(false,CRegExp::asciiOnly);
  if(!regex.RegComp("(?<word>[A-Za-z]+)-([0-9]+)",CRegExp::StudyRegExp)||
     regex.RegFind("xx abc-42 end",3)!=3||regex.GetFindLen()!=6||regex.GetSubCount()!=2||
     regex.GetMatch("word")!="abc"||regex.GetMatch(2)!="42"||regex.GetSubStart("word")!=3||
     regex.GetReplaceString("\\2:\\1")!="42:abc"||
     regex.RegFind("none")!=-1||!regex.GetMatch().empty())return false;
  SAY("KODI_WIIU_PCRE_ASCII match=3 bytes=6 captures=2 named=1 replacement=1 no_match=1");
  CRegExp utf(false,CRegExp::forceUtf8);
  const std::string text="x \xc3\xa9\xe2\x82\xac!";
  if(!utf.RegComp("\\p{L}+",CRegExp::StudyRegExp)||utf.RegFind(text,2)!=2||utf.GetMatch()!="\xc3\xa9"||utf.GetFindLen()!=2)
    return false;
  SAY("KODI_WIIU_PCRE_UNICODE property=1 byte_offset=2 byte_length=2");
  const std::string valid="A\xc3\xa9\xe2\x82\xac\xf1\x80\x80\x80";
  const std::string invalid="\xc0\xaf", truncated="\xe2\x82", mixed="\xff" "A\xc3\xa9";
  if(CUtf8Utils::checkStrForUtf8("")!=CUtf8Utils::plainAscii||
     CUtf8Utils::checkStrForUtf8("ASCII")!=CUtf8Utils::plainAscii||
     CUtf8Utils::checkStrForUtf8(valid)!=CUtf8Utils::utf8string||
     CUtf8Utils::FindValidUtf8Char(valid,0)!=0||CUtf8Utils::FindValidUtf8Char(valid,1)!=1||
     CUtf8Utils::FindValidUtf8Char(valid,2)!=3||CUtf8Utils::FindValidUtf8Char(valid,4)!=6||
     CUtf8Utils::FindValidUtf8Char(valid,7)!=std::string::npos||CUtf8Utils::RFindValidUtf8Char(valid,9)!=6||
     CUtf8Utils::isValidUtf8(invalid)||CUtf8Utils::isValidUtf8(truncated)||
     CUtf8Utils::FindValidUtf8Char(mixed,0)!=1)
    return false;
  SAY("KODI_WIIU_PCRE_UTF8 ascii=1 widths=1,2,3,4 overlong_rejected=1 truncated_rejected=1 resync=1");
  // Diagnostica del difetto originale F0: non è una validazione UTF8 completa.
  const std::string f0valid="\xf0\x9f\x8e\xae", f0overlong="\xf0\x80\x90\x80";
  if(CUtf8Utils::isValidUtf8(f0valid)||!CUtf8Utils::isValidUtf8(f0overlong))return false;
  SAY("KODI_WIIU_PCRE_UTF8_ORIGINAL_DIVERGENCE f0_valid_rejected=1 f0_overlong_accepted=1");
  CRegExp uncompiled;
  if(uncompiled.RegFind("text")!=-1||uncompiled.IsCompiled())return false;
  SAY("KODI_WIIU_PCRE_NEGATIVE uncompiled_rejected=1");
  const std::string entities="<r>A & B &bogus; &amp; &#x3F; &#0063; &lt;</r>";
  const std::string expected="A & B &bogus; & ? ? <";
  Xml exact,xml;
  // TinyXML1 SkipWhiteSpace returns null at exact end of input.
  // The original InternalParse forwards its pointer test, even when Error()==false.
  if(exact.InternalParse(entities,TIXML_ENCODING_UTF8)||exact.Error()||
     !exact.RootElement()||!exact.RootElement()->GetText()||expected!=exact.RootElement()->GetText())return false;
  if(!xml.InternalParse(entities+"\n",TIXML_ENCODING_UTF8)||xml.Error()||
     !xml.RootElement()||!xml.RootElement()->GetText()||expected!=xml.RootElement()->GetText())return false;
  Xml clean,bad;
  if(!clean.InternalParse("<r>simple</r>\n",TIXML_ENCODING_UTF8)||clean.Error()||
     std::string(clean.RootElement()->GetText())!="simple"||
     bad.InternalParse("<r><x></r>\n",TIXML_ENCODING_UTF8)||!bad.Error())return false;
  SAY("KODI_WIIU_PCRE_XML original_entity_repair=1 valid_entities=1 bare_amp=1 unknown_entity=1 malformed_rejected=1 explicit_utf8=1 exact_end_false_no_error=1 trailing_ws_true=1");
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
  REPORT("KODI_WIIU_PCRE_%s rc=%d (original regex UTF8 and XML entity repair)\n",ok?"PASS":"FAIL",ok?0:1);
  #if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  #endif
  return ok?0:1;
}
