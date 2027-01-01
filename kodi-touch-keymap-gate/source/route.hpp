#pragma once
#include "input/keymaps/touch/TouchTranslator.h"
#include "input/actions/Action.h"
#include "windowing/XBMC_events.h"
#include <memory>
namespace kodi_touch_route {
// Espliciti dati già risolti del player, nessun servizio fittizio.
struct PlaybackContext {bool pvrChannel=false;bool channelNumber=false;bool preview=false;bool menu=false;bool timeCode=false;};
const PlaybackContext& Playback();
class PlaybackScope {
public:explicit PlaybackScope(const PlaybackContext& c);~PlaybackScope();
 PlaybackScope(const PlaybackScope&)=delete;PlaybackScope& operator=(const PlaybackScope&)=delete;
private:const PlaybackContext* previous;
};
class Sink {
public:virtual ~Sink()=default;
 virtual void Immediate(const CAction& action)=0;
 virtual void Post(std::unique_ptr<CAction> action)=0;
};
bool RouteTouch(const XBMC_Event& newEvent,KODI::KEYMAP::CTouchTranslator* m_touchTranslator,int windowId,Sink& dispatch);
}
