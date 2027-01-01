#pragma once
#include "GUIMessage.h"
#include <memory>
#include <string>
namespace kodi_gui_action {
using Evaluator=bool(*)(const std::string&,int,const std::shared_ptr<CGUIListItem>&,void*);
using MessageSink=void(*)(const CGUIMessage&,bool,void*);
class Scope{
public:Scope(Evaluator evaluator,MessageSink sink,void* context);~Scope();
 Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;
private:Evaluator previousEvaluator;MessageSink previousSink;void* previousContext;
};
bool Evaluate(const std::string& condition,int context,const std::shared_ptr<CGUIListItem>& item);
void Send(const CGUIMessage& message,bool threadMode);
}
