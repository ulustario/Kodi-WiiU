// SPDX-License-Identifier: GPL-2.0-or-later
#include "animation_projection.hpp"
#include <iostream>
int main(){
 CGUITexture p;p.ResetAnimState();p.m_texture.m_textures.resize(2);p.m_texture.m_delays={75,125};p.m_texture.m_loops=3;
 unsigned n=0;bool ok=true;auto ck=[&](bool v,const char* s){++n;ok=v&&ok;std::cout<<s<<(v?" PASS":" FAIL")<<"\n";};
 auto tick=[&](unsigned time,bool changed,unsigned frame,int loop){return p.UpdateAnimFrame(time)==changed&&p.m_currentFrame==frame&&p.m_currentLoop==loop;};
 ck(p.m_lasttime==0&&p.m_currentFrame==0&&p.m_currentLoop==0,"reset");
 ck(tick(1000,false,0,0)&&p.m_lasttime==1000,"first");
 ck(tick(1074,false,0,0),"before_75");ck(tick(1075,true,1,0),"at_75");ck(tick(1199,false,1,0),"before_125");ck(tick(1200,true,0,1),"loop1");
 ck(tick(1275,true,1,1),"second_frame");ck(tick(1400,true,0,2),"loop2");ck(tick(1475,true,1,2),"last_frame");ck(tick(1600,false,1,2)&&p.m_lasttime==1475,"finite_stop");ck(tick(1750,false,1,2),"finite_still");
 p.ResetAnimState();p.m_texture.m_loops=0;ck(tick(2000,false,0,0)&&tick(2075,true,1,0)&&tick(2200,true,0,0),"infinite");ck(tick(2275,true,1,0)&&tick(2400,true,0,0),"infinite_again");
 p.ResetAnimState();ck(tick(UINT32_MAX-30,false,0,0),"wrap_start");ck(tick(43,false,0,0),"wrap_before");ck(tick(44,true,1,0),"wrap_exact");
 p.ResetAnimState();ck(tick(0,false,0,0)&&p.m_lasttime==0,"zero_sentinel");ck(tick(1,false,0,0)&&tick(76,true,1,0),"zero_then_advance");
 std::cout<<"KODI_ORIGINAL_ANIM_TIMING_HOST "<<(ok?"PASS":"FAIL")<<" checks="<<n<<"\n";return ok&&n==18?0:1;
}
