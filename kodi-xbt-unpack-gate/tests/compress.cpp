// SPDX-License-Identifier: GPL-2.0-or-later
#include <lzo/lzo1x.h>
#include <array>
#include <cstdio>
#include <vector>
int main(int argc,char** argv){
    if(argc!=2||lzo_init()!=LZO_E_OK)return 1;
    // 8x8 BGRA sintetico: quattro strisce ripetitive, non asset Kodi.
    constexpr std::array<unsigned char,16> stripe={0,0,255,255,0,255,0,255,255,0,0,255,255,255,255,255};
    std::array<unsigned char,256> data{};
    for(size_t n=0;n<data.size();++n)data[n]=stripe[n%stripe.size()];
    std::vector<unsigned char> packed(data.size()+data.size()/16+64+3);
    std::vector<lzo_align_t> work((LZO1X_1_MEM_COMPRESS+sizeof(lzo_align_t)-1)/sizeof(lzo_align_t));
    lzo_uint size=packed.size();
    if(lzo1x_1_compress(data.data(),data.size(),packed.data(),&size,work.data())!=LZO_E_OK||size>=data.size())return 2;
    std::array<unsigned char,256> decoded{};lzo_uint len=decoded.size();
    if(lzo1x_decompress_safe(packed.data(),size,decoded.data(),&len,nullptr)!=LZO_E_OK||len!=data.size()||decoded!=data)return 3;
    FILE* f=std::fopen(argv[1],"wb");if(!f)return 4;
    bool ok=std::fwrite(packed.data(),1,size,f)==size;ok=std::fclose(f)==0&&ok;return ok?0:5;
}
