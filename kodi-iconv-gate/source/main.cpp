/* Gate libiconv 1.17 esatto: API reale, dati sintetici, nessuna rete. */
#include <iconv.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <string>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
static_assert(sizeof(void*)==4,"PPC32");
#if !defined(__BYTE_ORDER__) || __BYTE_ORDER__ != __ORDER_BIG_ENDIAN__
#error "Wii U big endian"
#endif
#define SAY(s) OSReport("%s\n",s)
#else
#define SAY(s) std::puts(s)
#endif
namespace {
struct InAdapter { const char** p; operator char**() const { return const_cast<char**>(p); } operator const char**()const{return p;} };
bool convert(const char* from,const char* to,std::string src,std::string& dst)
{
  iconv_t cd=iconv_open(to,from);
  if(cd==(iconv_t)-1)return false;
  char buffer[128]={0};const char* in=src.data();size_t inleft=src.size();
  char* out=buffer;size_t outleft=sizeof(buffer);
  size_t rc=iconv(cd,InAdapter{&in},&inleft,&out,&outleft);
  const bool ok=rc!=(size_t)-1&&inleft==0;
  dst.assign(buffer,static_cast<size_t>(out-buffer));
  return iconv_close(cd)==0&&ok;
}
bool error_case(std::string src,int expected)
{
  iconv_t cd=iconv_open("UTF-16BE","UTF-8");
  if(cd==(iconv_t)-1)return false;
  char buffer[64]={0};const char* in=src.data();size_t inleft=src.size();char* out=buffer;size_t outleft=sizeof(buffer);
  errno=0;size_t rc=iconv(cd,InAdapter{&in},&inleft,&out,&outleft);int saved=errno;
  const bool ok=rc==(size_t)-1&&saved==expected&&inleft>0;
  return iconv_close(cd)==0&&ok;
}
bool overflow()
{
  iconv_t cd=iconv_open("UTF-8","UTF-16BE");
  if(cd==(iconv_t)-1)return false;
  std::string src("\x00\x41\xd8\x3c\xdf\xae",6);
  char first[1]={0},second[8]={0};const char* in=src.data();size_t inleft=src.size();
  char* out=first;size_t outleft=sizeof(first);
  errno=0;size_t rc=iconv(cd,InAdapter{&in},&inleft,&out,&outleft);int saved=errno;
  bool ok=rc==(size_t)-1&&saved==E2BIG&&inleft==4&&outleft==0&&first[0]=='A';
  out=second;outleft=sizeof(second);rc=iconv(cd,InAdapter{&in},&inleft,&out,&outleft);
  ok=ok&&rc!=(size_t)-1&&inleft==0&&std::string(second,static_cast<size_t>(out-second))=="\xf0\x9f\x8e\xae";
  return iconv_close(cd)==0&&ok;
}
}
int run()
{
  if(_libiconv_version!=0x0111)return 1;
  SAY("KODI_WIIU_ICONV_VERSION value=1.17 exact=1");
  const std::string utf8="A\xf0\x9f\x8e\xae";
  const std::string utf16be("\x00\x41\xd8\x3c\xdf\xae",6),utf16le("\x41\x00\x3c\xd8\xae\xdf",6);
  const std::string utf32be("\x00\x00\x00\x41\x00\x01\xf3\xae",8),utf32le("\x41\x00\x00\x00\xae\xf3\x01\x00",8);
  std::string dst;
  if(!convert("UTF-16BE","UTF-8",utf16be,dst)||dst!=utf8||
     !convert("UTF-16LE","UTF-8",utf16le,dst)||dst!=utf8||
     !convert("UCS-4BE","UTF-8",utf32be,dst)||dst!=utf8||
     !convert("UCS-4LE","UTF-8",utf32le,dst)||dst!=utf8||
     !convert("UTF-8","UTF-16BE",utf8,dst)||dst!=utf16be||
     !convert("UTF-8","UTF-16LE",utf8,dst)||dst!=utf16le)return 1;
  SAY("KODI_WIIU_ICONV_ENDIAN utf16be=1 utf16le=1 ucs4be=1 ucs4le=1 roundtrip=1 scalar=1f3ae");
  if(!convert("CP1252","UTF-8",std::string("\x80\xe9",2),dst)||dst!="\xe2\x82\xac\xc3\xa9"||
     !convert("UTF-8","CP1252",dst,dst)||dst!=std::string("\x80\xe9",2))return 1;
  SAY("KODI_WIIU_ICONV_LEGACY cp1252=1 euro=1 accent=1 roundtrip=1");
  errno=0;iconv_t invalid=iconv_open("X-KODI-GATE-INVALID","UTF-8");int saved=errno;
  if(invalid!=(iconv_t)-1){iconv_close(invalid);return 1;}
  if(saved!=EINVAL||!error_case(std::string("\xf0\x80\x90\x80",4),EILSEQ)||
     !error_case(std::string("\xe2\x82",2),EINVAL)||!overflow())return 1;
  SAY("KODI_WIIU_ICONV_ERRORS unknown_rejected=1 overlong_eilseq=1 truncated_einval=1 e2big_retry=1");
  SAY("KODI_WIIU_ICONV_PASS rc=0 (actual libiconv core)");
  return 0;
}

int main()
{
#if defined(__WIIU__)
  WHBProcInit();
#endif
  const int rc=run();
#if defined(__WIIU__)
  WHBProcStopRunning();(void)WHBProcIsRunning();WHBProcShutdown();
#endif
  return rc;
}
