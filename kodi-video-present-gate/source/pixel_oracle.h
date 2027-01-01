// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "local_playback.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
namespace kodi_video_present {
// Oracolo indipendente: filtro bilineare esplicito, BT.601/709 e quantizzazione
// RGBA8. Nessun uso della matrice originale o shader durante il confronto.
inline double Sample(const uint8_t* p,int stride,int w,int h,double u,double v){
 const double fx=u*w-.5,fy=v*h-.5;
 const int ix=static_cast<int>(std::floor(fx)),iy=static_cast<int>(std::floor(fy));
 const double dx=fx-ix,dy=fy-iy;
 auto at=[&](int x,int y){return double(p[std::clamp(y,0,h-1)*stride+std::clamp(x,0,w-1)]);};
 return (1-dy)*((1-dx)*at(ix,iy)+dx*at(ix+1,iy))+dy*((1-dx)*at(ix,iy+1)+dx*at(ix+1,iy+1));
}
inline unsigned PixelError(const kodi_local_playback::DecodedFrameView& f,const uint8_t* rgba,unsigned ow,unsigned oh){
 unsigned maxError=0;
 for(unsigned y=0;y<oh;y++)for(unsigned x=0;x<ow;x++){
  const double u=(x+.5)/ow,v=(oh-y-.5)/oh;
  const double Y=Sample(f.plane[0],f.stride[0],f.width,f.height,u,v);
  const double U=Sample(f.plane[1],f.stride[1],f.width/2,f.height/2,u,v);
  const double V=Sample(f.plane[2],f.stride[2],f.width/2,f.height/2,u,v);
  const double l=f.full_range?Y/255.:(Y-16.)/219.;
  const double cb=f.full_range?U/255.-.5:(U-128.)/224.;
  const double cr=f.full_range?V/255.-.5:(V-128.)/224.;
  const double kr=f.source_color_space==1?.2126:.299,kb=f.source_color_space==1?.0722:.114;
  const double r=l+2*(1-kr)*cr,b=l+2*(1-kb)*cb,g=(l-kr*r-kb*b)/(1-kr-kb);
  const double ref[]={r,g,b,1.};
  for(unsigned c=0;c<4;c++){
   const int q=static_cast<int>(std::lround(255*std::clamp(ref[c],0.,1.)));
   maxError=std::max(maxError,static_cast<unsigned>(std::abs(int(rgba[(y*ow+x)*4+c])-q)));
  }
 }
 return maxError;
}
}
