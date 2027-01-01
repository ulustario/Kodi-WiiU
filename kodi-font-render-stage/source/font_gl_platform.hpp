// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "rendering/gl/GLShader.h"
namespace kodi_font_platform {
class Scope {
public:
 explicit Scope(CGLShader& shader);
 ~Scope();
 Scope(const Scope&)=delete;
 Scope& operator=(const Scope&)=delete;
};
bool EnableShader();
void DisableShader();
bool IsDrawing();
GLint ShaderGetPos();
GLint ShaderGetCol();
GLint ShaderGetCoord0();
void VerifyGLState();
bool RejectAtlas();
bool Good();
}
