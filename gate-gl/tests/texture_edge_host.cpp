// SPDX-License-Identifier: GPL-2.0-or-later
#include "texture_edge_host.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstring>
#include <string>
namespace {
using Pixel=std::array<unsigned char,4>;
constexpr unsigned width=3, rows=2, pitch=64, physicalRows=3, guard=8;
constexpr std::array<Pixel,6> source{{
 {{32,64,255,255}},{{32,255,64,255}},{{255,64,32,255}},
 {{255,255,32,128}},{{64,255,255,64}},{{192,192,192,0}}
}};
}
int main(int argc,char** argv){
 if(argc!=2)return 2;
 const std::string mode=argv[1];
 if(mode!="original"&&mode!="fixed")return 2;
 std::array<unsigned char,guard+pitch*physicalRows+guard> buffer{};
 buffer.fill(0xa5);
 auto* pixels=buffer.data()+guard;
 for(unsigned y=0;y<rows;y++)for(unsigned x=0;x<width;x++)
    std::copy(source[y*width+x].begin(),source[y*width+x].end(),pixels+y*pitch+x*4);
 CTexture tex{width,rows,16,physicalRows,pixels,XB_FMT_A8R8G8B8};
 const bool layout=tex.GetPitch(width)==12&&tex.GetPitch(16)==pitch&&tex.GetRows(rows)==rows&&tex.GetBlockSize()==4;
 tex.ClampToEdge();
 bool input=true,first=true,second=true,wrongSecond=true,bottom=true;
 for(unsigned y=0;y<rows;y++)for(unsigned x=0;x<width;x++)
    input=input&&std::memcmp(pixels+y*pitch+x*4,source[y*width+x].data(),4)==0;
 for(unsigned x=width;x<16;x++){
    first=first&&std::memcmp(pixels+x*4,source[2].data(),4)==0;
    second=second&&std::memcmp(pixels+pitch+x*4,source[5].data(),4)==0;
    wrongSecond=wrongSecond&&std::memcmp(pixels+pitch+x*4,source[2].data(),4)==0;
 }
 bottom=std::memcmp(pixels+pitch*2,pixels+pitch,pitch)==0;
 const bool guards=std::all_of(buffer.begin(),buffer.begin()+guard,[](auto b){return b==0xa5;})&&
    std::all_of(buffer.end()-guard,buffer.end(),[](auto b){return b==0xa5;});
 const bool good=layout&&input&&first&&bottom&&guards&&(mode=="original"?!second&&wrongSecond:second&&!wrongSecond);
 std::printf("KODI_TEXTURE_EDGE_SOURCE_%s mode=%s layout=%u input=%u first=%u second=%u stale_first=%u bottom=%u guards=%u\n",
    good?"PASS":"FAIL",mode.c_str(),unsigned(layout),unsigned(input),unsigned(first),unsigned(second),unsigned(wrongSecond),unsigned(bottom),unsigned(guards));
 return good?0:1;
}
