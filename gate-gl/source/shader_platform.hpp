// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <string>
#include <vector>

namespace kodi_shader_platform {
enum Level { LOGDEBUG, LOGINFO, LOGERROR };
void Log(Level level,const char* message);
void Log(Level level,const char* format,const std::string& value);
void VerifyGLState();
unsigned ErrorCount();
void InitFileSystem();
void ShutdownFileSystem();
bool ReadShaderFile(const std::string& filename,std::string& output);
std::vector<std::string> Split(const std::string& input,const std::string& delimiter);
std::string Format(const char* fmt,int line);
std::string Join(const std::vector<std::string>& parts,const std::string& delimiter);
}
