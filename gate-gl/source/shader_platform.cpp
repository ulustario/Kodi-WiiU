// SPDX-License-Identifier: GPL-2.0-or-later
// Fornitore del gate Wii U, non implementazione generica del VFS Kodi.
#include "shader_platform.hpp"
#include <coreinit/debug.h>
#include <coreinit/filesystem.h>
#include <gl/gl.h>
#include <algorithm>
#include <array>
#include <cstdio>
#include <memory>
#include <new>

namespace kodi_shader_platform {
namespace {
bool fsReady=false;
unsigned glErrors=0;
constexpr size_t MaxShaderBytes=1024*1024;
bool validFilename(const std::string& filename) {
  if(filename.size()<6||filename.size()>128||filename.front()=='.'||
     filename.find("..")!=std::string::npos||filename.compare(filename.size()-5,5,".glsl")!=0)return false;
  for(unsigned char c:filename)
    if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='.'))return false;
  return true;
}
}
void Log(Level level,const char* message) {
  const char* label=level==LOGERROR?"error":level==LOGINFO?"info":"debug";
  const std::string text=message?message:"";
  for(size_t offset=0;offset<std::max<size_t>(1,text.size());offset+=512)
    OSReport("KODI_SHADER_LOG %s %s\n",label,text.substr(offset,512).c_str());
}
void Log(Level level,const char* format,const std::string& value) {
  std::string message(format);const auto pos=message.find("{}");
  if(pos!=std::string::npos)message.replace(pos,2,value);
  else message.append(" ").append(value);
  Log(level,message.c_str());
}
void VerifyGLState() {
  // Controllo effettivo, non il macro vuoto della release desktop.
  for(GLenum err=glGetError();err!=GL_NO_ERROR;err=glGetError()) {
    ++glErrors;OSReport("KODI_SHADER_GL_ERROR 0x%x\n",(unsigned)err);
  }
}
unsigned ErrorCount(){return glErrors;}
void InitFileSystem() {if(!fsReady){FSInit();fsReady=true;}}
void ShutdownFileSystem() {if(fsReady){FSShutdown();fsReady=false;}}
bool ReadShaderFile(const std::string& filename,std::string& output) {
  if(!fsReady||!validFilename(filename)) {
    OSReport("KODI_SHADER_FS_REJECT name=%s\n",filename.c_str());return false;
  }
  // CRenderSystemGL::GetShaderPath restituisce GL/1.5 per GLSL>=2.
  // Il gate usa solo i file GLSL150 forniti in /vol/content, non percorsi utente.
  const std::string path="/vol/content/system/shaders/GL/1.5/"+filename;
  std::unique_ptr<FSClient> client(new(std::nothrow) FSClient{});
  std::unique_ptr<FSCmdBlock> command(new(std::nothrow) FSCmdBlock{});
  if(!client||!command) {OSReport("KODI_SHADER_FS allocation failed\n");return false;}
  FSStatus status=FSAddClient(client.get(),FS_ERROR_FLAG_ALL);
  if(status!=FS_STATUS_OK) {
    OSReport("KODI_SHADER_FS path=%s result=%d bytes=0\n",path.c_str(),(int)status);return false;
  }
  FSInitCmdBlock(command.get());
  FSFileHandle file{};
  status=FSOpenFile(client.get(),command.get(),path.c_str(),"r",&file,FS_ERROR_FLAG_ALL);
  bool ok=status==FS_STATUS_OK;
  std::string content;
  int result=(int)status;
  if(ok) {
    FSStat stat{};
    status=FSGetStatFile(client.get(),command.get(),file,&stat,FS_ERROR_FLAG_ALL);
    ok=status==FS_STATUS_OK&&stat.size<=MaxShaderBytes;
    result=ok?0:status==FS_STATUS_OK?-10000:(int)status;
    if(ok) {
      try {content.reserve(stat.size);} catch(const std::bad_alloc&) {ok=false;result=-10002;}
    }
    alignas(64) std::array<uint8_t,4096> buffer{};
    size_t read=0;
    while(ok&&read<stat.size) {
      const auto count=static_cast<uint32_t>(std::min<size_t>(buffer.size(),stat.size-read));
      const int got=(int)FSReadFile(client.get(),command.get(),buffer.data(),1,count,file,0,FS_ERROR_FLAG_ALL);
      if(got<=0||static_cast<unsigned>(got)>count) {ok=false;result=got?got:-10001;break;}
      content.append(reinterpret_cast<const char*>(buffer.data()),(size_t)got);
      read+=(unsigned)got;
    }
    const FSStatus closeStatus=FSCloseFile(client.get(),command.get(),file,FS_ERROR_FLAG_ALL);
    if(closeStatus!=FS_STATUS_OK&&ok) {ok=false;result=(int)closeStatus;}
  }
  const FSStatus delStatus=FSDelClient(client.get(),FS_ERROR_FLAG_ALL);
  if(delStatus!=FS_STATUS_OK&&ok) {ok=false;result=(int)delStatus;}
  OSReport("KODI_SHADER_FS path=%s result=%d bytes=%u\n",path.c_str(),result,(unsigned)content.size());
  if(!ok)return false;
  // getline(file, string, '\0') originale: il primo NUL termina la lettura logica.
  const auto nul=content.find('\0');
  if(nul!=std::string::npos)content.resize(nul);
  output.swap(content);
  return true;
}
std::vector<std::string> Split(const std::string& input,const std::string& delimiter) {
  // Forma non limitata di StringUtils::SplitTo originale. Conserva ultima riga vuota.
  if(input.empty())return {};
  if(delimiter.empty())return {input};
  std::vector<std::string> result;
  size_t start=0;
  while(true) {
    const auto next=input.find(delimiter,start);
    result.emplace_back(input.substr(start,next==std::string::npos?next:next-start));
    if(next==std::string::npos)break;
    start=next+delimiter.size();
  }
  return result;
}
std::string Format(const char* fmt,int line) {
  // Unica forma usata da Shader.cpp: "{:3}: ".
  if(std::string(fmt)!="{:3}: ") {Log(LOGERROR,"Formato diagnostico inatteso");return {};}
  char buffer[32]{};
  std::snprintf(buffer,sizeof(buffer),"%3d: ",line);
  return buffer;
}
std::string Join(const std::vector<std::string>& parts,const std::string& delimiter) {
  std::string out;
  for(size_t i=0;i<parts.size();i++) {if(i)out+=delimiter;out+=parts[i];}
  return out;
}
}
