#include "label_boundary.hpp"
#include <cstdlib>
namespace kodi_label {
namespace {const Providers* current=nullptr;template<class T>T require(T fn){if(!fn)std::abort();return fn;}const Providers& active(){return *require(current);}}
Scope::Scope(const Providers& p):prior(current){current=&p;}Scope::~Scope(){current=prior;}
std::string Info(int i,int c,std::string* f,bool b){return require(active().info)(i,c,f,b);}
std::string Item(const CGUIListItem* p,int c,int i,std::string* f,bool b){return require(active().item)(p,c,i,f,b);}
std::string Localize(int i,bool t){return require(active().localize)(i,t);}
std::string Addon(const std::string& s,int i){return require(active().addon)(s,i);}
std::string Feature(const std::string& c,const std::string& f){return require(active().feature)(c,f);}
int Translate(const std::string& s,int c,bool b){return require(active().translate)(s,c,b);}
int RegisterVariable(const std::string& s,int c){return require(active().registerVariable)(s,c);}
}
