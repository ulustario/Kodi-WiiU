// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "guilib/TextureManager.h"
namespace kodi_gui_local_control {
class Scope {
public:
 explicit Scope(CGUITextureManager& manager);
 ~Scope();
 Scope(const Scope&)=delete;
 Scope& operator=(const Scope&)=delete;
};
CGUITextureManager& Manager();
}
