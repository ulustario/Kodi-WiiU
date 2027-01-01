#include "bridge.hpp"
namespace kodi_vpad_touch {
TouchEvent Bridge::Sample(bool present,bool touched,bool valid,uint16_t x,uint16_t y,int64_t time)
{
 if(time<0||time<lastTime)return TOUCH_NONE;
 if(!present)return TOUCH_NONE;
 lastTime=time;
 if(requireRelease){if(!touched)requireRelease=false;return TOUCH_NONE;}
 const auto event=touch_step(&state,present,touched,valid,x,y);
 switch(event){
 case TOUCH_DOWN:input.HandleTouchInput(TouchInputDown,state.x,state.y,time);break;
 case TOUCH_MOVE:
  input.UpdateTouchPointer(0,state.x,state.y,time);
  input.HandleTouchInput(TouchInputMove,state.x,state.y,time);
  break;
 case TOUCH_UP:input.HandleTouchInput(TouchInputUp,state.x,state.y,time);break;
 default:break;
 }
 // Solo un campione valido ancora premuto può far scadere la deadline.
 if(touched&&valid&&x<DRC_WIDTH&&y<DRC_HEIGHT&&state.active)
  input.AdvanceHold(time);
 return event;
}
TouchEvent Bridge::Disconnect(int64_t time){
 requireRelease=true;
 const auto event=touch_abort(&state);
 if(time<lastTime)time=lastTime;
 if(time<0)time=0;
 lastTime=time;
 if(event==TOUCH_ABORT)input.HandleTouchInput(TouchInputAbort,state.x,state.y,time);
 return event;
}
}
