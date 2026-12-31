// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <string>
namespace kodi_xbt_probe {
using Output=void(*)(const std::string&);
bool Run(const std::string& directory,Output output);
}
