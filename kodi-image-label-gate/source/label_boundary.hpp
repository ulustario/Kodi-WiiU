#pragma once
#include <string>
class CGUIListItem;
namespace kodi_label {
struct Providers {
 std::string(*info)(int,int,std::string*,bool)=nullptr;
 std::string(*item)(const CGUIListItem*,int,int,std::string*,bool)=nullptr;
 std::string(*localize)(int,bool)=nullptr;
 std::string(*addon)(const std::string&,int)=nullptr;
 std::string(*feature)(const std::string&,const std::string&)=nullptr;
 int(*translate)(const std::string&,int,bool)=nullptr;
 int(*registerVariable)(const std::string&,int)=nullptr;
};
class Scope {public:explicit Scope(const Providers&);~Scope();Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;private:const Providers* prior;};
std::string Info(int,int,std::string*,bool);
std::string Item(const CGUIListItem*,int,int,std::string*,bool);
std::string Localize(int,bool);
std::string Addon(const std::string&,int);
std::string Feature(const std::string&,const std::string&);
int Translate(const std::string&,int,bool);
int RegisterVariable(const std::string&,int);
}
