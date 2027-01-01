/* Ramo pubblico esplicito originale CXBMCTinyXML::Parse, senza fallback. */
#include "utils/XBMCTinyXML.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <cstdio>
#include <string>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
#define SAY(s) OSReport("%s\n",s)
#define SAY_STATUS(...) OSReport(__VA_ARGS__)
#else
#define SAY(s) std::puts(s)
#define SAY_STATUS(...) std::printf(__VA_ARGS__)
#endif
namespace {
bool text(const CXBMCTinyXML& doc,const std::string& expected)
{
  const auto* r=doc.RootElement();
  return r&&r->ValueStr()=="r"&&r->GetText()&&std::string(r->GetText())==expected;
}
bool gate()
{
  CXBMCTinyXML utf("fixture","cp1252");
  if(utf.GetSuggestedCharset()!="CP1252"||!utf.GetUsedCharset().empty()||
     !utf.Parse(std::string("<r>caf\xc3\xa9 & tea</r> "),TIXML_ENCODING_UTF8)||
     utf.Error()||!utf.GetSuggestedCharset().empty()||utf.GetUsedCharset()!="UTF-8"||
     !text(utf,"caf\xc3\xa9 & tea"))return false;
  SAY("KODI_WIIU_XML_EXPLICIT_UTF8 suggested_uppercase=1 suggested_cleared=1 used_utf8=1 entity_repair=1");
  CXBMCTinyXML legacy("fixture","utf-8");
  if(!legacy.Parse(std::string("<r>ascii</r> "),TIXML_ENCODING_LEGACY)||
     legacy.Error()||!legacy.GetSuggestedCharset().empty()||!legacy.GetUsedCharset().empty()||
     !text(legacy,"ascii"))return false;
  SAY("KODI_WIIU_XML_EXPLICIT_LEGACY ascii=1 suggested_cleared=1 used_empty=1");
  CXBMCTinyXML ends("fixture","utf-8");
  if(ends.Parse(std::string("<r>exact</r>"),TIXML_ENCODING_UTF8)||ends.Error()||
     !text(ends,"exact")||ends.GetUsedCharset()!="UTF-8"||!ends.GetSuggestedCharset().empty())return false;
  CXBMCTinyXML bad("fixture","cp1252");
  if(bad.Parse(std::string("<r><broken></r> "),TIXML_ENCODING_UTF8)||!bad.Error()||
     bad.GetUsedCharset()!="UTF-8"||!bad.GetSuggestedCharset().empty())return false;
  SAY("KODI_WIIU_XML_EXPLICIT_ORIGINAL exact_end_false_no_error=1 root_present=1 malformed_false_error=1 state_updated=1");
  // Solo guard diagnostico, NON comportamento del Parse(UNKNOWN) originale.
  CXBMCTinyXML unknown("fixture","cp1252");
  if(unknown.Parse(std::string("<r>ascii</r> "),TIXML_ENCODING_UNKNOWN)||
     unknown.GetSuggestedCharset()!="CP1252"||!unknown.GetUsedCharset().empty()||
     unknown.RootElement()!=nullptr||unknown.Error())return false;
  if(utf.Parse(std::string("<r>other</r> "),TIXML_ENCODING_UNKNOWN)||
     utf.GetUsedCharset()!="UTF-8"||!utf.GetSuggestedCharset().empty()||!text(utf,"caf\xc3\xa9 & tea")||utf.Error())return false;
  SAY("KODI_WIIU_XML_EXPLICIT_BOUNDARY unknown_rejected=1 no_fallback=1 fresh_state_preserved=1 prior_state_preserved=1");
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
  SAY_STATUS("KODI_WIIU_XML_EXPLICIT_%s rc=%d (bounded original explicit XML Parse)\n",ok?"PASS":"FAIL",ok?0:1);
  #if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  #endif
  return ok?0:1;
}
