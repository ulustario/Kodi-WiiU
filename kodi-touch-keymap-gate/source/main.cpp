// SPDX-License-Identifier: GPL-2.0-or-later
#include "route.hpp"
#include "input/WindowTranslator.h"
#include "guilib/WindowIDs.h"
#include "input/actions/ActionIDs.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include "bridge.hpp"
#include "touch_dispatch.hpp"
#include "input/touch/generic/GenericTouchActionHandler.h"
#include <tinyxml2.h>
#include <vector>
#include <iostream>
#include <cmath>
#if defined(__WIIU__)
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
void ck(const char* n,bool ok){++checks;fails+=!ok;emit(std::string("KODI_TOUCH_KEYMAP_CHECK ")+n+(ok?" PASS":" FAIL"));}
bool near(float a,float b){return std::fabs(a-b)<.001f;}
using KODI::KEYMAP::CTouchTranslator;
using kodi_touch_route::PlaybackContext;
struct Actions final:kodi_touch_route::Sink{
 std::vector<CAction> immediate;std::vector<std::unique_ptr<CAction>> queue;
 void Immediate(const CAction& a)override{immediate.push_back(a);}
 void Post(std::unique_ptr<CAction> a)override{queue.push_back(std::move(a));}
 void Clear(){immediate.clear();queue.clear();}
};
bool map(CTouchTranslator& t,int window,const char* xml){tinyxml2::XMLDocument d;if(d.Parse(xml)!=tinyxml2::XML_SUCCESS)return false;t.MapActions(window,d.RootElement());return true;}
bool mapped(CTouchTranslator& t,int w,int a,int p,int want,const char* str){int id=999;std::string value;return t.TranslateTouchAction(w,a,p,id,value)&&id==want&&value==str;}
XBMC_Event event(int a,int p=1){XBMC_Event e{};e.type=XBMC_TOUCH;e.touch.action=a;e.touch.pointers=p;e.touch.x=120;e.touch.y=50;e.touch.x2=3;e.touch.y2=-4;e.touch.x3=5;e.touch.y3=-6;return e;}
struct Pipe {CTouchTranslator& t;Actions& a;int focus=0;int x=0,y=0;bool valid=true;
 static void dispatch(const XBMC_Event& e,void* context){auto& p=*static_cast<Pipe*>(context);if(e.type==XBMC_SETFOCUS){p.focus++;p.x=e.focus.x;p.y=e.focus.y;}else p.valid=kodi_touch_route::RouteTouch(e,&p.t,WINDOW_HOME,p.a)&&p.valid;}
};
int main(){
#if defined(__WIIU__)
 WHBProcInit();
#endif
 emit("KODI_TOUCH_KEYMAP_START provider=actual_original_keymap_route");
 CServiceBroker::CreateLogging();PlaybackContext context;kodi_touch_route::PlaybackScope scope(context);CTouchTranslator t;
 ck("global_xml",map(t,-1,"<touch><TaP>leftclick</TaP><tap pointers='2'>rightclick</tap><longpress>contextmenu</longpress><pan>pangesture</pan><swipe direction='left'>left</swipe><swipe direction='up'>up</swipe></touch>"));
 ck("global_fallback",mapped(t,WINDOW_HOME,ACTION_TOUCH_TAP,1,ACTION_MOUSE_LEFT_CLICK,"leftclick"));
 ck("two_fingers",mapped(t,WINDOW_HOME,ACTION_TOUCH_TAP,2,ACTION_MOUSE_RIGHT_CLICK,"rightclick"));
 ck("pointer_zero_original",mapped(t,WINDOW_HOME,ACTION_TOUCH_TAP,0,ACTION_MOUSE_LEFT_CLICK,"leftclick"));
 ck("direction_xml",mapped(t,WINDOW_HOME,ACTION_GESTURE_SWIPE_LEFT,1,ACTION_MOVE_LEFT,"left")&&mapped(t,WINDOW_HOME,ACTION_GESTURE_SWIPE_UP,1,ACTION_MOVE_UP,"up"));
 ck("home_xml",map(t,WINDOW_HOME,"<touch><tap>select</tap><longpress>info</longpress></touch>"));
 ck("home_override",mapped(t,WINDOW_HOME,ACTION_TOUCH_TAP,1,ACTION_SELECT_ITEM,"select")&&mapped(t,WINDOW_HOME,ACTION_TOUCH_LONGPRESS,1,ACTION_SHOW_INFO,"info"));
 ck("merge_xml",map(t,WINDOW_HOME,"<touch><tap>back</tap></touch>"));
 ck("merge_preserves",mapped(t,WINDOW_HOME,ACTION_TOUCH_TAP,1,ACTION_NAV_BACK,"back")&&mapped(t,WINDOW_HOME,ACTION_TOUCH_LONGPRESS,1,ACTION_SHOW_INFO,"info"));
 ck("missing_window_global",mapped(t,WINDOW_SETTINGS_MENU,ACTION_TOUCH_TAP,1,ACTION_MOUSE_LEFT_CLICK,"leftclick"));
 ck("live_tv_xml",map(t,WINDOW_FULLSCREEN_LIVETV,"<touch><tap>stop</tap></touch>"));
 context.pvrChannel=true;context.channelNumber=true;
 ck("live_tv_virtual_fallback",CWindowTranslator::GetVirtualWindow(WINDOW_FULLSCREEN_VIDEO)==WINDOW_FULLSCREEN_LIVETV_INPUT&&mapped(t,WINDOW_FULLSCREEN_VIDEO,ACTION_TOUCH_TAP,1,ACTION_STOP,"stop"));
 context.channelNumber=false;context.preview=true;
 ck("live_preview_virtual",CWindowTranslator::GetVirtualWindow(WINDOW_FULLSCREEN_VIDEO)==WINDOW_FULLSCREEN_LIVETV_PREVIEW&&mapped(t,WINDOW_FULLSCREEN_VIDEO,ACTION_TOUCH_TAP,1,ACTION_STOP,"stop"));
 ck("radio_preview_virtual",CWindowTranslator::GetVirtualWindow(WINDOW_VISUALISATION)==WINDOW_FULLSCREEN_RADIO_PREVIEW);
 context.pvrChannel=false;context.preview=false;context.menu=true;ck("dvd_virtual",CWindowTranslator::GetVirtualWindow(WINDOW_FULLSCREEN_VIDEO)==WINDOW_VIDEO_MENU);
 context.menu=false;context.timeCode=true;ck("seek_virtual",CWindowTranslator::GetVirtualWindow(WINDOW_FULLSCREEN_VIDEO)==WINDOW_VIDEO_TIME_SEEK&&CWindowTranslator::GetVirtualWindow(WINDOW_VISUALISATION)==WINDOW_VIDEO_TIME_SEEK);
 context.timeCode=false;ck("normal_virtual",CWindowTranslator::GetVirtualWindow(WINDOW_FULLSCREEN_VIDEO)==WINDOW_FULLSCREEN_VIDEO);
 ck("addon_xml",map(t,WINDOW_ADDON_START,"<touch><tap>info</tap></touch>"));
 ck("addon_fallback",mapped(t,WINDOW_ADDON_START+1,ACTION_TOUCH_TAP,1,ACTION_SHOW_INFO,"info"));
 ck("invalid_xml_rejected",!map(t,WINDOW_HOME,"<touch>"));
 ck("unknown_named_xml",map(t,WINDOW_HOME,"<touch><unknown>select</unknown><rotate>fixture-unknown</rotate></touch>"));
 int id=999;std::string as;ck("unknown_mapping_absent",!t.TranslateTouchAction(WINDOW_HOME,ACTION_GESTURE_ROTATE,1,id,as)&&id==ACTION_NONE);
 Actions sink;auto e=event(ACTION_TOUCH_TAP);
 ck("route_tap",kodi_touch_route::RouteTouch(e,&t,WINDOW_HOME,sink)&&sink.immediate.size()==1&&sink.queue.size()==1&&sink.immediate[0].GetID()==ACTION_MOUSE_MOVE&&near(sink.immediate[0].GetAmount(0),120)&&near(sink.immediate[0].GetAmount(1),50)&&sink.queue[0]->GetID()==ACTION_NAV_BACK);
 sink.Clear();e=event(ACTION_GESTURE_PAN);
 ck("route_pan",kodi_touch_route::RouteTouch(e,&t,WINDOW_HOME,sink)&&sink.immediate.empty()&&sink.queue.size()==1&&sink.queue[0]->GetID()==ACTION_GESTURE_PAN&&near(sink.queue[0]->GetAmount(0),120)&&near(sink.queue[0]->GetAmount(1),50)&&near(sink.queue[0]->GetAmount(2),3)&&near(sink.queue[0]->GetAmount(3),-4)&&near(sink.queue[0]->GetAmount(4),5)&&near(sink.queue[0]->GetAmount(5),-6));
 sink.Clear();e=event(ACTION_GESTURE_BEGIN);
 ck("route_begin_passthrough",kodi_touch_route::RouteTouch(e,&t,WINDOW_HOME,sink)&&sink.queue.size()==1&&sink.queue[0]->GetID()==ACTION_GESTURE_BEGIN);
 sink.Clear();e=event(ACTION_GESTURE_ABORT);
 ck("route_abort_passthrough",kodi_touch_route::RouteTouch(e,&t,WINDOW_HOME,sink)&&sink.queue.size()==1&&sink.queue[0]->GetID()==ACTION_GESTURE_ABORT);
 sink.Clear();e=event(ACTION_GESTURE_END);
 ck("route_end_passthrough",kodi_touch_route::RouteTouch(e,&t,WINDOW_HOME,sink)&&sink.queue.size()==1&&sink.queue[0]->GetID()==ACTION_GESTURE_END);
 sink.Clear();e=event(ACTION_GESTURE_ROTATE);
 ck("route_unmapped",!kodi_touch_route::RouteTouch(e,&t,WINDOW_HOME,sink)&&sink.queue.empty()&&sink.immediate.empty());
 // Real original recognizer -> XBMC_Event -> original keymap routing -> CAction ownership.
 sink.Clear();auto& input=CGenericTouchInputHandler::GetInstance();auto& action=CGenericTouchActionHandler::GetInstance();input.RegisterHandler(&action);input.SetScreenDPI(160);
 Pipe pipe{t,sink};{kodi_touch_dispatch::Scope dispatch(&Pipe::dispatch,nullptr,&pipe);kodi_vpad_touch::Bridge b(input);b.Sample(true,true,true,250,100,100000000);b.Sample(true,false,false,0,0,200000000);}
 ck("recognizer_route_tap",pipe.valid&&pipe.focus==1&&pipe.x==250&&pipe.y==100&&sink.immediate.size()==1&&sink.immediate[0].GetID()==ACTION_MOUSE_MOVE&&near(sink.immediate[0].GetAmount(),250)&&sink.queue.size()==1&&sink.queue[0]->GetID()==ACTION_NAV_BACK);
 sink.Clear();{kodi_touch_dispatch::Scope dispatch(&Pipe::dispatch,nullptr,&pipe);kodi_vpad_touch::Bridge b(input);b.Sample(true,true,true,250,100,1000000000);b.Sample(true,true,true,150,100,1100000000);b.Sample(true,false,false,0,0,1200000000);}
 ck("recognizer_route_swipe",pipe.valid&&pipe.focus==2&&sink.immediate.empty()&&sink.queue.size()==4&&sink.queue[0]->GetID()==ACTION_GESTURE_BEGIN&&sink.queue[1]->GetID()==ACTION_GESTURE_PAN&&near(sink.queue[1]->GetAmount(2),-100)&&sink.queue[2]->GetID()==ACTION_MOVE_LEFT&&sink.queue[3]->GetID()==ACTION_GESTURE_END);
 input.UnregisterHandler();t.Clear();id=999;ck("clear",!t.TranslateTouchAction(WINDOW_HOME,ACTION_TOUCH_TAP,1,id,as)&&id==ACTION_NONE);
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 emit("KODI_TOUCH_KEYMAP_RESULT checks="+std::to_string(checks)+" failure="+std::to_string(fails));
 const bool ok=checks==31&&!fails;
 emit(ok?"KODI_TOUCH_KEYMAP_PASS":"KODI_TOUCH_KEYMAP_FAIL");
#if defined(__WIIU__)
 WHBProcShutdown();
#endif
 return ok?0:1;
}
