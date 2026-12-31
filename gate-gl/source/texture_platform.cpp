// SPDX-License-Identifier: GPL-2.0-or-later
#include "texture_platform.hpp"
#include "shader_platform.hpp"
#include <cstdio>
#include <cmath>
#include <cstdlib>
#include <mutex>
#include <string>
#include <vector>

namespace kodi_texture_platform {
namespace {
struct PackingSentinel {char byte;void* pointer;};
static_assert(offsetof(PackingSentinel,pointer)==alignof(void*),"Texture.h pack non deve propagarsi al provider");
CGraphicContext* activeContext=nullptr;
const RESOLUTION_INFO* activeResolution=nullptr;
CGLShader *solidShader=nullptr,*textureShader=nullptr,*noBlendShader=nullptr,*multiShader=nullptr,*multiColorShader=nullptr,*current=nullptr;
ShaderMode lastMode=ShaderMode::DEFAULT;
std::vector<unsigned> pending;
bool failed=false;
}
Scope::Scope(CGraphicContext& context,CGLShader& solid,CGLShader& textured,
             CGLShader* noBlend,CGLShader* multi,CGLShader* multiColor) {
  if(activeContext||!pending.empty())std::abort();
  activeContext=&context;solidShader=&solid;textureShader=&textured;
  noBlendShader=noBlend;multiShader=multi;multiColorShader=multiColor;failed=false;lastMode=ShaderMode::DEFAULT;
}
Scope::~Scope() {
  // Il chiamante (render thread) deve drenare la coda prima di uscire.
  if(!pending.empty()||current||activeResolution)std::abort();
  activeContext=nullptr;solidShader=textureShader=noBlendShader=multiShader=multiColorShader=nullptr;
}
CGraphicContext& Context() {
  if(!activeContext)std::abort();
  return *activeContext;
}
ResolutionScope::ResolutionScope(const RESOLUTION_INFO& resolution) {
  if(!activeContext||activeResolution||resolution.iWidth<=0||resolution.iHeight<=0
      ||!std::isfinite(resolution.fPixelRatio)||resolution.fPixelRatio<=0)std::abort();
  activeResolution=&resolution;
}
ResolutionScope::~ResolutionScope(){activeResolution=nullptr;}
const RESOLUTION_INFO& RenderResolution(const CGraphicContext& context) {
  if(!activeResolution||activeContext!=&context)std::abort();
  return *activeResolution;
}
ShaderMode LastShaderMode(){return lastMode;}
void GetRenderVersion(unsigned int& major,unsigned int& minor) {
  major=minor=0;
  const auto* version=reinterpret_cast<const char*>(glGetString(GL_VERSION));
  if(!version||std::sscanf(version,"%u.%u",&major,&minor)!=2)failed=true;
}
unsigned int GetMaxTextureSize() {
  GLint size=0; glGetIntegerv(GL_MAX_TEXTURE_SIZE,&size);
  if(size<=0){failed=true;return 0;}
  return static_cast<unsigned int>(size);
}
unsigned int GetMinDXTPitch() {return 0;} // valore originale CRenderSystemBase
bool SupportsNPOT(bool dxt) {
  unsigned major=0,minor=0;GetRenderVersion(major,minor);
  // Solo NPOT non compressi gia' collaudati; non dichiarare DXT verificato.
  return !dxt&&major>=3;
}
void RejectLegacyMipmap() {
  failed=true;
  kodi_shader_platform::Log(kodi_shader_platform::LOGERROR,"Legacy pre-GL3 automatic mipmaps unsupported");
}
void ReportAllocationError(size_t bytes) {
  failed=true;
  const auto msg="Texture allocation failed: "+std::to_string(bytes);
  kodi_shader_platform::Log(kodi_shader_platform::LOGERROR,msg.c_str());
}
void ReportTruncation(const char* axis,unsigned int size,unsigned int max) {
  const auto msg=std::string("Texture ")+axis+" truncated from "+std::to_string(size)+" to "+std::to_string(max);
  kodi_shader_platform::Log(kodi_shader_platform::LOGERROR,msg.c_str());
}
void ReleaseHwTexture(unsigned int texture) {
  if(!activeContext)std::abort();
  std::lock_guard<CGraphicContext> lock(*activeContext);
  pending.push_back(texture);
}
unsigned PendingReleases() {
  if(!activeContext)std::abort();
  std::lock_guard<CGraphicContext> lock(*activeContext);
  return pending.size();
}
void FlushReleases() {
  if(!activeContext)std::abort();
  std::lock_guard<CGraphicContext> lock(*activeContext);
  for(unsigned texture:pending) {
    const GLuint id=texture;
    glDeleteTextures(1,&id);
  }
  pending.clear();
}
void EnableShader(ShaderMode mode) {
  if(!activeContext||current)std::abort();
  lastMode=mode;
  switch(mode){
    case ShaderMode::DEFAULT:current=solidShader;break;
    case ShaderMode::TEXTURE:current=textureShader;break;
    case ShaderMode::TEXTURE_NOBLEND:current=noBlendShader;break;
    case ShaderMode::MULTI:current=multiShader;break;
    case ShaderMode::MULTI_BLENDCOLOR:current=multiColorShader;break;
  }
  GLint program=0,valid=0;
  if(!current||!current->Enable()){failed=true;return;}
  glGetProgramiv(current->ProgramHandle(),GL_VALIDATE_STATUS,&valid);
  glGetIntegerv(GL_CURRENT_PROGRAM,&program);
  if(valid!=GL_TRUE||program!=static_cast<GLint>(current->ProgramHandle()))failed=true;
}
GLint ShaderGetPos(){return current?current->GetPosLoc():-1;}
GLint ShaderGetCoord0(){return current?current->GetCord0Loc():-1;}
GLint ShaderGetCoord1(){return current?current->GetCord1Loc():-1;}
GLint ShaderGetUniCol(){return current?current->GetUniColLoc():-1;}
void DisableShader() {
  if(current)current->Disable();
  current=nullptr;
}
bool ShaderOK(){return !failed&&current==nullptr;}
}
