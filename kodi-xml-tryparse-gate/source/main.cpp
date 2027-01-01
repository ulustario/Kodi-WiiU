/* Metodo protetto originale TryParse, nessun servizio lingua o parser sostitutivo. */
#include "utils/XBMCTinyXML.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <cstdio>
#include <string>
namespace {
class Probe final : public CXBMCTinyXML
{
public:
  using CXBMCTinyXML::TryParse;
};
bool text(const Probe& doc,const std::string& expected)
{
  const auto* r=doc.RootElement();
  return r&&r->ValueStr()=="r"&&r->GetText()&&std::string(r->GetText())==expected;
}
bool gate()
{
  Probe utf;
  if(!utf.TryParse("<r>caf\xc3\xa9 & tea</r> ","UTF-8")||utf.Error()||
     utf.GetUsedCharset()!="UTF-8"||!text(utf,"caf\xc3\xa9 & tea"))return false;
  Probe cp;
  if(!cp.TryParse("<r>caf\xe9 & tea</r> ","CP1252")||cp.Error()||
     cp.GetUsedCharset()!="CP1252"||!text(cp,"caf\xc3\xa9 & tea"))return false;
  std::puts("KODI_WIIU_XML_TRYPARSE_EXPLICIT utf8=1 cp1252=1 entity_repair=1 used_charset=1");
  Probe ends;
  if(!ends.TryParse("<r>exact</r>","UTF-8")||ends.Error()||!text(ends,"exact"))return false;
  Probe legacy;
  if(!legacy.TryParse("<r>ascii</r> ","")||legacy.Error()||!legacy.GetUsedCharset().empty()||!text(legacy,"ascii"))return false;
  std::puts("KODI_WIIU_XML_TRYPARSE_ORIGINAL exact_end_no_error_true=1 explicit_legacy_ascii=1");
  const std::string raw16("\x00\x3c\x00\x72\x00\x2f\x00\x3e",8);
  if(cp.TryParse(raw16,"UTF-16BE")||cp.Error()||cp.GetUsedCharset()!="CP1252"||!text(cp,"caf\xc3\xa9 & tea"))return false;
  if(cp.TryParse(std::string("<r>")+std::string(1,'\xff')+"</r> ","utf-8")||
     cp.Error()||cp.GetUsedCharset()!="CP1252"||!text(cp,"caf\xc3\xa9 & tea"))return false;
  if(cp.TryParse("<r>raw</r> ","UTF8")||cp.Error()||cp.GetUsedCharset()!="CP1252"||!text(cp,"caf\xc3\xa9 & tea"))return false;
  std::puts("KODI_WIIU_XML_TRYPARSE_CONVERSION_FAILURE strict_utf16_bytes=1 malformed_alias=1 unsupported_alias=1 original_prior_tree_preserved=1");
  if(cp.TryParse("<r><broken></r> ","UTF-8")||!cp.Error()||cp.RootElement()!=nullptr||cp.GetUsedCharset()!="CP1252")return false;
  if(!cp.TryParse("<r>fresh</r> ","UTF-8")||cp.Error()||cp.GetUsedCharset()!="UTF-8"||!text(cp,"fresh"))return false;
  std::puts("KODI_WIIU_XML_TRYPARSE_ERROR actual_xml_error=1 tree_cleared=1 original_used_charset_preserved=1 recovery=1");
  return true;
}
}
int main()
{
  bool ok=!CServiceBroker::IsLoggingUp();
  if(ok)CServiceBroker::CreateLogging();
  if(ok)ok=CServiceBroker::IsLoggingUp()&&gate();
  if(CServiceBroker::IsLoggingUp())CServiceBroker::DestroyLogging();
  spdlog::shutdown();
  if(ok)ok=!CServiceBroker::IsLoggingUp();
  std::printf("KODI_WIIU_XML_TRYPARSE_%s rc=%d (bounded original XML TryParse)\n",ok?"PASS":"FAIL",ok?0:1);
  return ok?0:1;
}
