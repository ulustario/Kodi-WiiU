// SPDX-License-Identifier: GPL-2.0-or-later
#include "bridge.hpp"
#include "touch_dispatch.hpp"
#include "input/touch/generic/GenericTouchActionHandler.h"
#include "input/actions/ActionIDs.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <vector>
#include <iostream>
#include <cmath>
#if defined(__WIIU__)
#include "vpad_source.hpp"
#include <coreinit/debug.h>
#include <whb/proc.h>
static_assert(sizeof(void*)==4 && __BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big-endian");
#endif
unsigned checks=0,fails=0;
void emit(const std::string& line){
#if defined(__WIIU__)
 OSReport("%s\n",line.c_str());
#else
 std::cout<<line<<"\n";
#endif
}
void ck(const char* n,bool ok){++checks;fails+=!ok;emit(std::string("KODI_VPAD_TOUCH_CHECK ")+n+(ok?" PASS":" FAIL"));}
bool near(float a,float b){return std::fabs(a-b)<.001f;}
struct Events{std::vector<XBMC_Event> events;static void on(const XBMC_Event& e,void* c){static_cast<Events*>(c)->events.push_back(e);}
 bool focus(size_t i,int x,int y){return i<events.size()&&events[i].type==XBMC_SETFOCUS&&events[i].focus.x==x&&events[i].focus.y==y;}
 bool action(size_t i,int id,float x,float y){return i<events.size()&&events[i].type==XBMC_TOUCH&&events[i].touch.action==id&&near(events[i].touch.x,x)&&near(events[i].touch.y,y)&&events[i].touch.pointers==1;}
};
int main(){
#if defined(__WIIU__)
 WHBProcInit();
#endif
 emit("KODI_VPAD_TOUCH_START provider=actual_original_recognizer");
 CServiceBroker::CreateLogging();
 auto& input=CGenericTouchInputHandler::GetInstance();auto& action=CGenericTouchActionHandler::GetInstance();input.RegisterHandler(&action);input.SetScreenDPI(160);
 Events e;kodi_touch_dispatch::Scope scope(&Events::on,nullptr,&e);kodi_vpad_touch::Bridge b(input);
 ck("idle_reject",b.Sample(false,true,true,100,100,0)==TOUCH_NONE&&b.Sample(true,true,false,100,100,1)==TOUCH_NONE&&b.Sample(true,true,true,854,0,2)==TOUCH_NONE&&b.Sample(true,false,false,0,0,3)==TOUCH_NONE&&e.events.empty());
 ck("tap_down",b.Sample(true,true,true,100,200,100000000)==TOUCH_DOWN&&e.focus(0,100,200)&&e.events.size()==1);
 ck("minor_move",b.Sample(true,true,true,103,201,110000000)==TOUCH_MOVE&&e.events.size()==1);
 ck("tap_up",b.Sample(true,false,false,0,0,120000000)==TOUCH_UP&&e.events.size()==2&&e.action(1,ACTION_TOUCH_TAP,103,201)&&!b.active());
 e.events.clear();
 b.Sample(true,true,true,200,100,1000000000);b.Sample(true,true,true,200,100,1499000000);ck("hold_before",e.events.size()==1&&e.focus(0,200,100));
 b.Sample(false,true,true,200,100,1500000000);b.Sample(true,true,false,200,100,1500000000);ck("hold_invalid_no_action",e.events.size()==1);
 b.Sample(true,true,true,200,100,1500000001);ck("hold_exact",e.events.size()==2&&e.action(1,ACTION_TOUCH_LONGPRESS,200,100));
 b.Sample(true,true,true,200,100,1600000000);b.Sample(true,false,false,0,0,1700000000);ck("hold_once_no_tap",e.events.size()==2&&!b.active());
 e.events.clear();b.Sample(true,true,true,100,100,2000000000);
 b.Sample(true,true,true,140,100,2100000000);
 ck("pan_begin",e.events.size()==3&&e.focus(0,100,100)&&e.action(1,ACTION_GESTURE_BEGIN,100,100)&&e.action(2,ACTION_GESTURE_PAN,140,100));
 ck("pan_values",e.events.size()==3&&near(e.events[2].touch.x2,40)&&near(e.events[2].touch.y2,0)&&near(e.events[2].touch.x3,400)&&near(e.events[2].touch.y3,0));
 b.Sample(true,true,true,220,100,2200000000);
 ck("pan_cont",e.events.size()==4&&e.action(3,ACTION_GESTURE_PAN,220,100)&&near(e.events[3].touch.x2,80)&&near(e.events[3].touch.x3,800));
 b.Sample(true,false,false,0,0,2300000000);
 ck("swipe_right",e.events.size()==6&&e.action(4,ACTION_GESTURE_SWIPE_RIGHT,220,100)&&near(e.events[4].touch.x2,400)&&near(e.events[4].touch.x3,100)&&near(e.events[4].touch.y3,100));
 ck("pan_end_order",e.events.size()==6&&e.action(5,ACTION_GESTURE_END,400,0)&&near(e.events[5].touch.x2,220)&&near(e.events[5].touch.y2,100)&&near(e.events[5].touch.x3,120));
 e.events.clear();b.Sample(true,true,true,300,300,3000000000);b.Sample(true,true,true,200,300,3100000000);b.Sample(true,false,false,0,0,3200000000);
 ck("swipe_left",e.events.size()==5&&e.action(3,ACTION_GESTURE_SWIPE_LEFT,200,300)&&near(e.events[3].touch.x2,-500));
 e.events.clear();b.Sample(true,true,true,300,300,4000000000);b.Sample(true,true,true,300,200,4100000000);b.Sample(true,false,false,0,0,4200000000);
 ck("swipe_up",e.events.size()==5&&e.action(3,ACTION_GESTURE_SWIPE_UP,300,200)&&near(e.events[3].touch.y2,-500));
 e.events.clear();b.Sample(true,true,true,300,300,5000000000);b.Sample(true,true,true,300,400,5100000000);b.Sample(true,false,false,0,0,5200000000);
 ck("swipe_down",e.events.size()==5&&e.action(3,ACTION_GESTURE_SWIPE_DOWN,300,400)&&near(e.events[3].touch.y2,500));
 e.events.clear();b.Sample(true,true,true,100,100,6000000000);b.Sample(true,true,true,220,100,6200000000);b.Sample(true,false,false,0,0,6600000000);
 ck("slow_pan_no_swipe",e.events.size()==4&&e.action(3,ACTION_GESTURE_END,200,0));
 e.events.clear();b.Sample(true,true,true,10,20,7000000000);ck("backwards_rejected",b.Sample(true,true,true,100,100,6999000000)==TOUCH_NONE&&e.events.size()==1);
 ck("disconnect_abort",b.Disconnect(7100000000)==TOUCH_ABORT&&e.events.size()==2&&e.action(1,ACTION_GESTURE_ABORT,0,0)&&!b.active());
 b.Sample(true,true,true,10,20,7600000000);ck("release_required",e.events.size()==2&&!b.active());b.Sample(true,false,false,0,0,7700000000);b.Sample(true,true,true,853,479,7800000000);b.Sample(true,false,false,0,0,7900000000);
 ck("reconnect_tap",e.events.size()==4&&e.focus(2,853,479)&&e.action(3,ACTION_TOUCH_TAP,853,479));
 ck("no_window_query",action.QuerySupportedGestures(10,20)==0);
#if defined(__WIIU__)
 // Prova separata: chiamata vera VPADRead e ramo di calibrazione WUT.
 // I valori osservati non cambiano la classificazione sintetica e non
 // attestano un tocco fisico (Cemu può restituire un campione vuoto).
 kodi_vpad_touch::Bridge physical(input);
 const auto poll=kodi_vpad_touch::Poll(physical);
 emit("KODI_VPAD_TOUCH_NATIVE_POLL count="+std::to_string(poll.count)+" error="+std::to_string(int(poll.error))+" touched="+std::to_string(poll.touched)+" calibration_called="+std::to_string(poll.calibrationCalled)+" calibrated_valid="+std::to_string(poll.calibratedValid)+" xy="+std::to_string(poll.x)+","+std::to_string(poll.y)+" physical=NOT_VERIFIED");
 physical.Disconnect(0);
 // Input raw sintetico separato, passato all'API di calibrazione reale.
 VPADTouchData raw{};raw.x=2048;raw.y=2048;raw.touched=1;raw.validity=VPAD_VALID;
 const auto calibrated=kodi_vpad_touch::Calibrate(raw);
 const bool valid=calibrated.validity==VPAD_VALID&&calibrated.touched&&calibrated.x<DRC_WIDTH&&calibrated.y<DRC_HEIGHT;
 emit("KODI_VPAD_TOUCH_NATIVE_CALIBRATION synthetic_raw=2048,2048 got="+std::to_string(calibrated.x)+","+std::to_string(calibrated.y)+" validity="+std::to_string(int(calibrated.validity))+" touched="+std::to_string(calibrated.touched)+" valid="+std::to_string(valid)+" physical=NOT_VERIFIED");
#endif
 input.UnregisterHandler();CServiceBroker::DestroyLogging();spdlog::shutdown();
 emit("KODI_VPAD_TOUCH_RESULT checks="+std::to_string(checks)+" failure="+std::to_string(fails));
 const bool ok=checks==22&&!fails;
 emit(ok?"KODI_VPAD_TOUCH_PASS":"KODI_VPAD_TOUCH_FAIL");
#if defined(__WIIU__)
 WHBProcShutdown();
#endif
 return ok?0:1;
}
