// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "windowing/GraphicContext.h"
#include "rendering/gl/GLShader.h"
#pragma pack(push)
#include "guilib/Texture.h"
#pragma pack(pop)
#include <cstddef>

namespace kodi_texture_platform {
enum class ShaderMode { DEFAULT,TEXTURE,TEXTURE_NOBLEND,MULTI,MULTI_BLENDCOLOR };
class Scope {
public:
  Scope(CGraphicContext& context,CGLShader& solid,CGLShader& textured,
        CGLShader* noBlend=nullptr,CGLShader* multi=nullptr,CGLShader* multiColor=nullptr);
  ~Scope();
  Scope(const Scope&)=delete;
  Scope& operator=(const Scope&)=delete;
};
CGraphicContext& Context();
ShaderMode LastShaderMode();
void GetRenderVersion(unsigned int& major,unsigned int& minor);
unsigned int GetMaxTextureSize();
unsigned int GetMinDXTPitch();
bool SupportsNPOT(bool dxt);
void ReportAllocationError(size_t bytes);
void RejectLegacyMipmap();
void ReportTruncation(const char* axis,unsigned int size,unsigned int max);
void ReleaseHwTexture(unsigned int texture);
unsigned PendingReleases();
void FlushReleases();
void EnableShader(ShaderMode mode);
GLint ShaderGetPos();
GLint ShaderGetCoord0();
GLint ShaderGetCoord1();
GLint ShaderGetUniCol();
void DisableShader();
bool ShaderOK();
void DrawQuadOriginalBody(const CRect& rect,UTILS::COLOR::Color color,CTexture* texture,const CRect* uv);
}
