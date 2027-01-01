#include "control_boundary.hpp"
#include <cstdlib>
namespace kodi_control {
namespace {const Services* current=nullptr;template<class T>T require(T fn){if(!fn)std::abort();return fn;}const Services& active(){return *require(current);}}
Scope::Scope(const Services& s):prior(current){current=&s;}
Scope::~Scope(){current=prior;}
GraphicsContext& Graphics(){return *require(active().graphics);}
std::optional<bool> SendToParentWindow(int parent,CGUIMessage& m){return require(active().parentWindow)(parent,m);}
bool SendToWindowManager(CGUIMessage& m){return require(active().windowManager)(m);}
int GetMouseState(){return require(active().mouseGet)();}
void SetMouseState(int v){require(active().mouseSet)(v);}
INFO::InfoPtr Register(const std::string& s,int c){return require(active().registerCondition)(s,c);}
std::string Label(int i,int c){return require(active().label)(i,c);}
std::string ItemLabel(const CGUIListItem* p,int c,int i){return require(active().itemLabel)(p,c,i);}
UTILS::COLOR::Color Color(const std::string& s){return require(active().color)(s);}
void DrawQuad(const CRect& r,UTILS::COLOR::Color c){require(active().drawQuad)(r,c);}
void Profile(CGUIControl* p,bool begin){if(active().profile)active().profile(p,begin);}
}
