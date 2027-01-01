// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
#include <string>
#include <vector>
namespace kodi_font_base_platform {
inline constexpr char FixturePath[]="fs:/vol/content/font/diagnostic.ttf";
bool ReadFont(const std::string& path,std::vector<uint8_t>& bytes);
}
