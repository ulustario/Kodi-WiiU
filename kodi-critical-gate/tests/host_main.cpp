// SPDX-License-Identifier: GPL-2.0-or-later
#include "critical_probe.hpp"
#include <cstdio>
namespace {void Print(const std::string& s){std::puts(s.c_str());}}
int main(){return kodi_critical::Run(Print)?0:1;}
