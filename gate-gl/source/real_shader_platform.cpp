// SPDX-License-Identifier: GPL-2.0-or-later
#include "real_shader_platform.hpp"
#include <gl/gl.h>
#include <cstdlib>

namespace kodi_real_shader_platform {
namespace {
const CGraphicContext* activeContext=nullptr;
int activeHeight=0;
}
Inputs::Inputs(const CGraphicContext& context,int framebufferHeight) {
  if(activeContext||framebufferHeight<=0) std::abort();
  activeContext=&context;
  activeHeight=framebufferHeight;
}
Inputs::~Inputs() {
  activeContext=nullptr;
  activeHeight=0;
}
const TransformMatrix& GuiMatrix() {
  if(!activeContext) std::abort();
  return activeContext->GetGUIMatrix();
}
void GetViewPort(CRect& rect) {
  if(!activeContext||activeHeight<=0) std::abort();
  GLint viewport[4]{};
  glGetIntegerv(GL_VIEWPORT,viewport);
  // Come CRenderSystemGL::GetViewPort, ma leggendo il viewport reale del
  // backend GL anziche' lo stato memorizzato del renderer completo.
  rect.x1=viewport[0];
  rect.y1=activeHeight-viewport[1]-viewport[3];
  rect.x2=viewport[0]+viewport[2];
  rect.y2=rect.y1+viewport[3];
}
} // namespace kodi_real_shader_platform
