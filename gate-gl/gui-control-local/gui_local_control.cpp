// SPDX-License-Identifier: GPL-2.0-or-later
#include "gui_local_control.hpp"
#include <cstdlib>
namespace kodi_gui_local_control {
namespace {CGUITextureManager* current=nullptr;}
Scope::Scope(CGUITextureManager& manager){if(current)std::abort();current=&manager;}
Scope::~Scope(){current=nullptr;}
CGUITextureManager& Manager(){if(!current)std::abort();return *current;}
}
