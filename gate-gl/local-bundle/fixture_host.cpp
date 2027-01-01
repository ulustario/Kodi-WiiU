#include "guilib/TextureBundleXBT.h"
#include "guilib/XBTFReader.h"
#include "bundle_layout.hpp"
#include <iostream>
using namespace kodi_local_bundle;
int main(int argc,char** argv){
if(argc!=2)return 2;
CXBTFReader r;CXBTFFile f;unsigned n=0;auto ck=[&](bool v,const char* s){++n;if(!v){std::cerr<<s<<" FAIL\n";std::exit(1);}std::cout<<s<<" PASS\n";};const std::string base=argv[1];
ck(CTextureBundleXBT::Normalize("  TEXTURES\\EDGE.PNG  ")=="textures/edge.png","actual_normalize");
ck(r.Open(base+"/gui-valid.xbt"),"valid-open");ck(r.GetFiles().size()==4,"valid-files");ck(r.Get("textures/edge.png",f)&&f.GetFrames().size()==1,"edge");ck(Validate(f.GetFrames()[0],4096).has_value()&&!f.GetFrames()[0].IsPacked(),"edge-layout");ck(r.Get("textures/stripes.png",f)&&f.GetFrames().size()==1,"stripe");ck(Validate(f.GetFrames()[0],4096).has_value()&&f.GetFrames()[0].IsPacked(),"stripe-layout");ck(r.Get("textures/pulse.png",f)&&f.GetFrames().size()==2&&f.GetLoop()==3,"pulse");ck(f.GetFrames()[0].GetDuration()==75&&f.GetFrames()[1].GetDuration()==125,"pulse-duration");ck(f.GetFrames()[0].HasAlpha()&&!f.GetFrames()[1].HasAlpha(),"pulse-alpha");ck(r.Get("textures/empty.png",f)&&f.GetFrames().empty(),"empty");ck(r.Open(base+"/gui-invalid.xbt")&&r.GetFiles().size()==7,"invalid-open");
for(const char* name:{"short","huge","dxt","duration"}){auto p="textures/"+std::string(name)+".png";ck(r.Get(p,f)&&f.GetFrames().size()==1&&!Validate(f.GetFrames()[0],4096),name);}
ck(r.Get("textures/lzo-bad.png",f)&&f.GetFrames().size()==1&&Validate(f.GetFrames()[0],4096).has_value(),"lzo-bad-valid-layout");ck(r.Get("textures/loops.png",f)&&f.GetLoop()==0xffffffffu,"loops-overflow");ck(r.Get("textures/anim-bad.png",f)&&f.GetFrames().size()==2&&Validate(f.GetFrames()[0],4096)&&Validate(f.GetFrames()[1],4096),"anim-bad-valid-layout");ck(r.Open(base+"/gui-wrapped.xbt")&&r.Get("textures/wrapped.png",f)&&!Validate(f.GetFrames()[0],4096),"wrapped-host-layout");r.Close();ck(!r.IsOpen(),"closed");std::cout<<"BUNDLE_FIXTURES_HOST_PASS checks="<<n<<"\n";
}
