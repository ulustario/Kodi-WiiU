#pragma once
#include "windowing/XBMC_events.h"
#include "guilib/GUIMessage.h"
namespace kodi_touch_dispatch {
using EventSink=void(*)(const XBMC_Event&,void*);
using QuerySink=bool(*)(CGUIMessage&,void*);
class Scope {
public:
 Scope(EventSink event,QuerySink query,void* context);~Scope();
 Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;
private:EventSink previousEvent;QuerySink previousQuery;void* previousContext;
};
void Emit(const XBMC_Event& event);
bool Query(CGUIMessage& msg);
}
