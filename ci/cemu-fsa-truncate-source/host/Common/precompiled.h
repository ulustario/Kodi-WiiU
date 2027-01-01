#pragma once
#include <cassert>
#include <cstdint>
#include <string>
#include <optional>
#include <vector>
#include <memory>
#include <iostream>
#include <fstream>
#include <filesystem>
#include <cstring>
#include <cstdio>
#include <strings.h>
namespace fs=std::filesystem;
using uint64=uint64_t;
using uint32=uint32_t;
using uint16=uint16_t;
using uint8=uint8_t;
using sint32=int32_t;
#define cemu_assert(a) assert(a)
namespace boost { inline bool iequals(const std::string&a,const std::string&b){return strcasecmp(a.c_str(),b.c_str())==0;} }
