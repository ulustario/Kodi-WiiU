#include "guilib/TextureManager.h"
#include <iostream>
int main(){unsigned n=0;bool ok=true;auto ck=[&](bool v,const char* s){++n;ok=v&&ok;std::cout<<s<<(v?" PASS":" FAIL")<<"\n";};using M=CGUITextureManager;
ck(M::CanLoad("textures/edge.png"),"relative");ck(M::CanLoad("textures\\edge.png"),"relative_backslash");ck(!M::CanLoad(""),"empty");ck(!M::CanLoad("https://fixture"),"scheme");ck(!M::CanLoad("special://skin"),"special");ck(!M::CanLoad("/absolute"),"absolute");ck(!M::CanLoad("\\absolute"),"absolute_backslash");ck(!M::CanLoad("C:\\fixture"),"dos");ck(!M::CanLoad(std::string("tex\0bad",7)),"null");ck(M::CanLoad("TEXTURES/EDGE.PNG"),"mixed_case");return ok&&n==10?0:1;}
