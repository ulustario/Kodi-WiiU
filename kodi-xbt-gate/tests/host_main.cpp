// SPDX-License-Identifier: GPL-2.0-or-later
#include "reader_probe.hpp"
#include <cstdio>
namespace {void Print(const std::string& line){std::puts(line.c_str());}}
int main(int argc,char** argv){return argc==2&&kodi_xbt_probe::Run(argv[1],Print)?0:1;}
