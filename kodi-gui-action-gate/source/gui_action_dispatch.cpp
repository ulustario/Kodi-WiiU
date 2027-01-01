#include "gui_action_dispatch.hpp"
#include <cstdlib>
namespace kodi_gui_action {
namespace {Evaluator eval=nullptr;MessageSink send=nullptr;void* context=nullptr;}
Scope::Scope(Evaluator e,MessageSink s,void* c):previousEvaluator(eval),previousSink(send),previousContext(context){eval=e;send=s;context=c;}
Scope::~Scope(){eval=previousEvaluator;send=previousSink;context=previousContext;}
bool Evaluate(const std::string& c,int win,const std::shared_ptr<CGUIListItem>& item){if(!eval)std::abort();return eval(c,win,item,context);}
void Send(const CGUIMessage& m,bool t){if(!send)std::abort();send(m,t,context);}
}
