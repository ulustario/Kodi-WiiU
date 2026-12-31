// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <string>
namespace kodi_critical {using Output=void(*)(const std::string&);bool Run(Output);}
