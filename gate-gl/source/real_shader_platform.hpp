// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "windowing/GraphicContext.h"

namespace kodi_real_shader_platform {
// Il gate passa il vero contesto originale e altezza del render target.
// Nessuna emulazione di CServiceBroker, nessun servizio fittizio.
const TransformMatrix& GuiMatrix();
void GetViewPort(CRect& rect);
class Inputs {
public:
  Inputs(const CGraphicContext& context,int framebufferHeight);
  ~Inputs();
  Inputs(const Inputs&)=delete;
  Inputs& operator=(const Inputs&)=delete;
};
} // namespace kodi_real_shader_platform
