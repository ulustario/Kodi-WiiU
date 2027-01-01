#include "touch_dispatch.hpp"
namespace kodi_touch_dispatch {
namespace {EventSink eventSink=nullptr;QuerySink querySink=nullptr;void* context=nullptr;}
Scope::Scope(EventSink e,QuerySink q,void* c):previousEvent(eventSink),previousQuery(querySink),previousContext(context){eventSink=e;querySink=q;context=c;}
Scope::~Scope(){eventSink=previousEvent;querySink=previousQuery;context=previousContext;}
void Emit(const XBMC_Event& e){if(eventSink)eventSink(e,context);}
bool Query(CGUIMessage& m){return querySink&&querySink(m,context);}
}
