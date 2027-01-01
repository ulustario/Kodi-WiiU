/* XML charset detection: original methods with explicit static conversion. */
#include "utils/CharsetDetection.h"
#include "utils/CharsetConverter.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <cstdio>
#include <string>
#include <iconv.h>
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
bool detect(const std::string& bytes,bool expected,const std::string& code)
{
  std::string out="stale";
  const bool got=CCharsetDetection::DetectXmlEncoding(bytes,out);
  return got==expected&&out==code;
}
std::string wide_ascii(const std::string& ascii,unsigned width,bool be)
{
  std::string b;
  for(unsigned char c:ascii)
  {
    for(unsigned i=0;i<width;++i)b+=char(i==(be?width-1:0)?c:0);
  }
  return b;
}
std::string declaration(const char* encoding)
{
  return std::string("<?xml version='1.0' encoding='")+encoding+"'?><r/> ";
}
bool gate()
{
  if(_libiconv_version!=0x0111)return false;
  const std::string ascii=declaration("CP1252");
  if(!detect(std::string("\xef\xbb\xbf",3)+ascii,true,"UTF-8")||
     !detect(std::string("\xfe\xff",2)+wide_ascii(ascii,2,true),true,"UTF-16BE")||
     !detect(std::string("\xff\xfe\0\0",4)+wide_ascii(ascii,4,false),true,"UTF-32LE")||
     !detect(std::string("\0\0\xfe\xff",4)+wide_ascii(ascii,4,true),true,"UTF-32BE")||
     !detect(std::string("\xff\xfe",2)+wide_ascii(ascii,2,false),true,"UTF-16LE")||
     !detect(std::string("\x84\x31\x95\x33",4)+ascii,true,"GB18030"))return false;
  SAY("KODI_WIIU_CHARSET_DETECT_BOM utf8=1 utf16be_le=1 utf32be_le=1 gb18030=1 precedence=1");
  if(!detect(declaration("cp1252"),true,"CP1252")||
     !detect(declaration("utf-8"),true,"UTF-8")||
     !detect(declaration("utf-7"),true,"UTF-7")||
     !detect(declaration("utf-16be"),false,"")||
     !detect("<root/>",false,"")||!detect("x",false,"")||
     !detect("<root>"+declaration("UTF-8"),false,""))return false;
  SAY("KODI_WIIU_CHARSET_DETECT_DECL ascii_case=1 utf8=1 utf7=1 wrong_multibyte_rejected=1 no_decl=1 short=1 not_first=1");
  if(!detect(wide_ascii(declaration("UTF-16"),2,true),true,"UTF-16BE")||
     !detect(wide_ascii(declaration("UTF-16BE"),2,false),true,"UTF-16LE")||
     !detect(wide_ascii(declaration("CP1252"),2,true),true,"UTF-16BE")||
     !detect(wide_ascii(declaration("UTF-32"),4,false),true,"UTF-32LE")||
     !detect(wide_ascii(declaration("UCS-4LE"),4,true),true,"UCS-4BE"))return false;
  SAY("KODI_WIIU_CHARSET_DETECT_WIDE utf16be=1 utf16le_wrong_decl=1 utf16_conflict=1 utf32le=1 ucs4be_wrong_decl=1");
  std::string ebcdic;
  if(!CCharsetConverter::utf8To("EBCDIC-CP-US","<?xml version='1.0'?><r/> ",ebcdic)||
     ebcdic.size()<4||ebcdic.substr(0,4)!=std::string("\x4c\x6f\xa7\x94",4)||
     !detect(ebcdic,true,"EBCDIC-CP-US"))return false;
  if(!detect(wide_ascii(declaration("UTF-16BE"),2,true),true,"")||
     !detect(wide_ascii(declaration("UCS-4LE"),4,false),true,""))return false;
  // Byte index 4 in original UTF7 test means real signature at index 3
  // is not detected, while an unrelated byte at index 4 can pass.
  if(CCharsetDetection::GetBomEncoding("+/v8-")!=""||
     CCharsetDetection::GetBomEncoding("+/vX2")!="UTF-7")return false;
  SAY("KODI_WIIU_CHARSET_DETECT_ORIGINAL ebcdic=1 equal_decl_returns_empty=1 utf7_signature_false_negative=1 utf7_wrong_offset_false_positive=1");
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
  SAY_STATUS("KODI_WIIU_CHARSET_DETECT_%s rc=%d (bounded original XML detection)\n",ok?"PASS":"FAIL",ok?0:1);
  #if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
  #endif
  return ok?0:1;
}
