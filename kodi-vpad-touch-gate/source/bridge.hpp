#pragma once
#include "input/touch/generic/GenericTouchInputHandler.h"
#include "touch_state.h"
namespace kodi_vpad_touch {
// Ingresso: coordinate calibrate DRC 854x480. Nessuna coordinata inventata.
class Bridge{
public:
 explicit Bridge(CGenericTouchInputHandler& input):input(input){}
 TouchEvent Sample(bool present,bool touched,bool valid,uint16_t x,uint16_t y,int64_t time);
 TouchEvent Disconnect(int64_t time);
 bool active()const{return state.active;}
private:
 CGenericTouchInputHandler& input;TouchState state{};bool requireRelease=false;int64_t lastTime=-1;
};
}
