/* CCharsetConverter: solo metodi statici originali e libiconv reale. */
#include "utils/CharsetConverter.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <cstdio>
#include <iconv.h>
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
bool gate()
{
  if(_libiconv_version!=0x0111)return false;
  std::string dst="not empty";
  const std::string cp("\x80\xe9",2),utf8="\xe2\x82\xac\xc3\xa9";
  if(!CCharsetConverter::ToUtf8("CP1252",cp,dst,true)||dst!=utf8||
     !CCharsetConverter::utf8To("CP1252",utf8,dst)||dst!=cp||
     !CCharsetConverter::ToUtf8("CP1252","",dst,true)||!dst.empty())return false;
  const std::string embedded("A\0B",3);
  if(!CCharsetConverter::ToUtf8("CP1252",embedded,dst,true)||dst!=embedded)return false;
  SAY("KODI_WIIU_CHARSET_STATIC_LEGACY cp1252=1 roundtrip=1 empty=1 embedded_nul=1");
  const std::string scalar="A\xf0\x9f\x8e\xae",be("\x00\x41\xd8\x3c\xdf\xae",6),le("\x41\x00\x3c\xd8\xae\xdf",6);
  if(!CCharsetConverter::ToUtf8("UTF-16BE",be,dst,false)||dst!=scalar||
     !CCharsetConverter::ToUtf8("UTF-16LE",le,dst,false)||dst!=scalar)return false;
  // Il terminatore originale di una stringa byte viene contato: strict fallisce per UTF16.
  if(CCharsetConverter::ToUtf8("UTF-16BE",be,dst,true)||!dst.empty()||
     CCharsetConverter::ToUtf8("UTF-16LE",le,dst,true)||!dst.empty())return false;
  SAY("KODI_WIIU_CHARSET_STATIC_UTF16 be=1 le=1 lenient_valid=1 original_strict_byte_terminator_rejected=1");
  std::u16string words;std::u32string dwords;
  if(!CCharsetConverter::utf8To("UTF-16BE",scalar,words)||
     std::string(reinterpret_cast<const char*>(words.data()),words.size()*sizeof(char16_t))!=be||
     !CCharsetConverter::utf8To("UCS-4BE",scalar,dwords)||
     std::string(reinterpret_cast<const char*>(dwords.data()),dwords.size()*sizeof(char32_t))!=std::string("\x00\x00\x00\x41\x00\x01\xf3\xae",8))return false;
  if(!CCharsetConverter::utf8To("UTF-16BE",scalar,dst)||dst!=be+std::string(1,'\0'))return false;
  SAY("KODI_WIIU_CHARSET_STATIC_WIDE utf16_typed=1 ucs4_typed=1 original_byte_output_extra_nul=1");
  const std::string invalid("\xff" "A",2);
  if(!CCharsetConverter::ToUtf8("UTF-8",invalid,dst,true)||dst!=invalid)return false;
  if(CCharsetConverter::ToUtf8("UTF8",invalid,dst,true)||!dst.empty()||
     CCharsetConverter::ToUtf8("UTF8",invalid,dst,false)||!dst.empty())return false;
  if(CCharsetConverter::ToUtf8("utf-8",invalid,dst,true)||!dst.empty()||
     !CCharsetConverter::ToUtf8("utf-8",invalid,dst,false)||dst!="A")return false;
  SAY("KODI_WIIU_CHARSET_STATIC_NEGATIVE original_utf8_fast_path_unvalidated=1 alias_strict_rejected=1 alias_lenient_skipped=1 unsupported_alias_rejected=1");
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
  SAY_STATUS("KODI_WIIU_CHARSET_STATIC_%s rc=%d (original bounded static conversion)\n",ok?"PASS":"FAIL",ok?0:1);
  #if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  #endif
  return ok?0:1;
}
