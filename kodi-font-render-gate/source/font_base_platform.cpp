// SPDX-License-Identifier: GPL-2.0-or-later
#include "font_base_platform.hpp"
#include <array>
#include <cstdio>
namespace kodi_font_base_platform {
bool ReadFont(const std::string& path,std::vector<uint8_t>& bytes){
 bytes.clear();
 if(path!=FixturePath)return false;
 std::FILE* file=std::fopen(path.c_str(),"rb");
 if(!file)return false;
 std::array<uint8_t,3489> data{};
 const size_t count=std::fread(data.data(),1,data.size(),file);
 const bool read=count==3488&&std::feof(file)&&!std::ferror(file);
 const bool closed=std::fclose(file)==0;
 if(!read||!closed)return false;
 bytes.assign(data.begin(),data.begin()+count);
 return true;
}
}
